"""OpponentModel: minimal 2-stat behavioral tracking with confidence gating.

5.4.0: Reduced from 11 Bayesian stats + 5 raw postflop stats + 4 per-position stats
(20 dimensions) to just VPIP and PFR. Rationale:
  - Only VPIP/PFR have enough observations to converge in 200-hand Swiss (~8 obs each)
  - All other stats (3bet, fold_to_cbet, barrel folds, donk, etc.) get 0-2 observations
    per opponent → prior-dominated → pure noise
  - Per-position tracking (5.3.3) splits already-scarce samples into even smaller buckets
  - 5.3.4 ablation confirmed positional counter-strategy is net-negative (E6)

Design: track raw counts only (no Bayesian priors), compute Laplace-smoothed estimates,
apply confidence gating for all downstream exploitation decisions.
"""

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, Optional

from config import Config


@dataclass
class OpponentProfile:
    """Per-opponent profile: just VPIP and PFR with raw counts.

    Laplace smoothing: (positive + prior_strength) / (total + 2 * prior_strength)
    where prior_strength = 3 (weak prior toward population mean).
    """

    def __init__(self):
        self.vpip_opps: int = 0       # VPIP opportunities (first preflop action)
        self.vpip_active: int = 0     # VPIP positives (did NOT fold)
        self.pfr_opps: int = 0        # PFR opportunities (same as VPIP opps)
        self.pfr_active: int = 0      # PFR positives (raised)
        self.hands_observed: int = 0

    @property
    def vpip(self) -> float:
        """Laplace-smoothed VPIP estimate."""
        return (self.vpip_active + 3.0) / max(self.vpip_opps + 6.0, 1.0)

    @property
    def pfr(self) -> float:
        """Laplace-smoothed PFR estimate."""
        return (self.pfr_active + 2.0) / max(self.pfr_opps + 8.0, 1.0)

    @property
    def raw_vpip(self) -> float:
        """Raw VPIP (no smoothing), 0 if no data."""
        if self.vpip_opps == 0:
            return 0.0
        return self.vpip_active / self.vpip_opps

    @property
    def raw_pfr(self) -> float:
        """Raw PFR (no smoothing), 0 if no data."""
        if self.pfr_opps == 0:
            return 0.0
        return self.pfr_active / self.pfr_opps

    @property
    def confidence(self) -> float:
        """Confidence score: 0.0 (no data) → 1.0 (20+ hands)."""
        return min(1.0, self.hands_observed / 20.0)

    # ── Exploit detection flags ──
    # All require confidence >= 0.5 (10+ hands) AND clear deviation from baseline

    @property
    def is_loose(self) -> bool:
        """VPIP >> 0.25 baseline: calls too wide. Exploit: value bet bigger, bluff less."""
        return self.confidence >= 0.5 and self.raw_vpip > 0.40

    @property
    def is_tight(self) -> bool:
        """VPIP << 0.25 baseline: folds too much. Exploit: bluff more, steal more."""
        return self.confidence >= 0.5 and self.raw_vpip < 0.15

    @property
    def is_aggressive_opener(self) -> bool:
        """PFR >> 0.20 baseline: opens too wide. Exploit: defend wider, 3bet lighter."""
        return self.confidence >= 0.5 and self.raw_pfr > 0.35

    @property
    def is_passive_opener(self) -> bool:
        """PFR << 0.20 baseline: only raises strong. Exploit: fold more to their raises."""
        return self.confidence >= 0.5 and self.raw_pfr < 0.12

    def signals(self) -> dict:
        """Return minimal signal dict. Compatible with downstream consumers."""
        return {
            "vpip": self.vpip,
            "pfr": self.pfr,
            "raw_vpip": self.raw_vpip,
            "raw_pfr": self.raw_pfr,
            "hands": self.hands_observed,
            "confidence": self.confidence,
            "is_loose": self.is_loose,
            "is_tight": self.is_tight,
            "is_aggressive_opener": self.is_aggressive_opener,
            "is_passive_opener": self.is_passive_opener,
            # Backwards-compatible defaults for deleted stats
            "threebet": 0.10,
            "fold_to_open": 0.50,
            "fold_to_3bet": 0.60,
            "fold_to_cbet": 0.50,
            "fold_to_cbet_dry": 0.60,
            "fold_to_cbet_wet": 0.40,
            "fold_to_2nd_barrel": 0.50,
            "fold_to_3rd_barrel": 0.40,
            "check_raise": 0.05,
            "donk": 0.05,
            "postflop_aggression": 1.0,
            "raise_when_faced": 0.10,
            "re_raise_freq": 0.15,
            "avg_bet_size": 0.66,
            "wtsd_strength": 0.50,
            "lp_pfr": 0.25,
            "ep_pfr": 0.20,
            "lp_vpip": 0.30,
            "ep_vpip": 0.28,
            "is_positional": False,
        }


class OpponentModel:
    """Tracks VPIP/PFR for all opponents across the match.

    refresh() processes completed hands from match_action_log.
    Profile lookups return OpponentProfile or None for unknown opponents.
    """

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.profiles: Dict[str, OpponentProfile] = defaultdict(OpponentProfile)
        self.processed_hands: set = set()

    def refresh(self, ctx):
        current_hand = _parse_hand_number(ctx.state.get("hand_id", ""))
        if current_hand is None:
            return
        grouped: Dict[int, list] = defaultdict(list)
        for entry in ctx.match_action_log:
            hn = entry.get("hand_num")
            if isinstance(hn, int) and hn < current_hand:
                grouped[hn].append(entry)
        for hand_num, entries in grouped.items():
            if hand_num in self.processed_hands:
                continue
            self._consume_hand(entries, ctx.hero_id)
            self.processed_hands.add(hand_num)

    def _consume_hand(self, entries, hero_id):
        """Track VPIP/PFR from one completed hand.

        VPIP opportunity = first preflop action per opponent.
        PFR opportunity = same event (did they VPIP by raising?).
        """
        if not entries:
            return

        pf_first_act = set()  # opponents who've had their first preflop action
        hands_counted = set()

        for entry in entries:
            bot_id = entry.get("bot_id")
            action = entry.get("action")
            entry_street = entry.get("street", "")

            if not bot_id or not action or bot_id == hero_id:
                continue
            if entry_street != "preflop":
                continue

            profile = self.profiles[bot_id]

            if bot_id not in hands_counted:
                hands_counted.add(bot_id)
                profile.hands_observed += 1

            is_first = bot_id not in pf_first_act
            if not is_first:
                continue  # only track first preflop action

            pf_first_act.add(bot_id)
            profile.vpip_opps += 1
            profile.pfr_opps += 1

            if action != "fold":
                profile.vpip_active += 1
            if action in ("raise", "all_in"):
                profile.pfr_active += 1

    def profile(self, bot_id) -> Optional[OpponentProfile]:
        return self.profiles.get(bot_id) if bot_id else None

    def signals(self, bot_id) -> dict:
        p = self.profile(bot_id)
        if p is None:
            return _default_signals()
        return p.signals()

    def classify(self, bot_id) -> str:
        """Simplified classification for backwards compatibility."""
        p = self.profile(bot_id)
        if p is None:
            return "unknown"
        if p.is_loose:
            return "station" if p.raw_pfr < 0.20 else "maniac"
        if p.is_tight:
            return "nit"
        if p.is_aggressive_opener:
            return "aggressive"
        return "regular"


def _default_signals():
    p = OpponentProfile()
    return p.signals()


def _parse_hand_number(hand_id):
    marker = hand_id.rsplit("_h", 1)
    if len(marker) != 2:
        return None
    try:
        return int(marker[1])
    except ValueError:
        return None
