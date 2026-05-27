"""OpponentModel: Bayesian behavioral profiles with confidence scoring.

5.0 principle: every stat has positive AND negative observations. No stat
is estimated without the right opportunity having occurred. Confidence is
explicitly modeled and propagates into range and risk decisions.

Key improvements over 4.3:
- Explicit confidence levels (low/medium/high)
- Opportunity-gated stats (only count 3bet when facing a raise)
- fold_to_open and fold_to_3bet tracked separately
- No postflop stats from match_action_log (engine doesn't support them)
"""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from config import Config


@dataclass
class Estimate:
    """A stat estimate with explicit sample tracking."""
    value: float
    opportunities: int
    confidence: str  # low / medium / high

    @staticmethod
    def from_counts(positive: int, total: int, prior_alpha: float, prior_beta: float) -> "Estimate":
        value = (positive + prior_alpha) / (total + prior_alpha + prior_beta)
        if total >= 20:
            conf = "high"
        elif total >= 8:
            conf = "medium"
        else:
            conf = "low"
        return Estimate(value=value, opportunities=total, confidence=conf)


@dataclass
class OpponentProfile:
    """Per-opponent behavioral profile with explicit confidence.

    Every probability field records both positive and negative observations.
    Every action ratio defines the "opportunity event" (e.g., facing open
    is required before 3bet can be observed).
    """

    PRIORS = {
        "vpip":            (6, 14),
        "pfr":             (4, 16),
        "threebet":        (2, 18),
        "fold_to_open":    (10, 10),
        "fold_to_3bet":    (12, 8),
    }

    def __init__(self, prior_scale: float = 0.4):
        self.n_obs = {k: 0 for k in self.PRIORS}
        self.n_pos = {k: 0 for k in self.PRIORS}
        self.prior_scale = prior_scale
        self.hands_observed = 0

    def stat(self, name: str) -> float:
        alpha, beta = self.PRIORS[name]
        alpha *= self.prior_scale
        beta *= self.prior_scale
        return (self.n_pos[name] + alpha) / (self.n_obs[name] + alpha + beta)

    def estimate(self, name: str) -> Estimate:
        alpha, beta = self.PRIORS[name]
        alpha *= self.prior_scale
        beta *= self.prior_scale
        return Estimate.from_counts(self.n_pos[name], self.n_obs[name], alpha, beta)

    def observe(self, name: str, was_positive: bool):
        if name not in self.n_obs:
            return
        self.n_obs[name] += 1
        if was_positive:
            self.n_pos[name] += 1

    def signals(self, cfg: Config) -> dict:
        vpip_pct = self.stat("vpip")
        pfr_pct = self.stat("pfr")
        return {
            "vpip": vpip_pct,
            "pfr": pfr_pct,
            "threebet": self.stat("threebet"),
            "fold_to_open": self.stat("fold_to_open"),
            "fold_to_3bet": self.stat("fold_to_3bet"),
            # Neutral defaults for stats the engine can't track
            "fold_to_cbet": 0.50,
            "fold_to_2nd_barrel": 0.50,
            "fold_to_3rd_barrel": 0.40,
            "check_raise": 0.05,
            "donk": 0.05,
            "postflop_aggression": 0.50,
            "raise_when_faced": 0.10,
            "avg_bet_size": 0.55,
            "hands": self.hands_observed,
        }

    def confidence(self) -> str:
        if self.hands_observed >= 20:
            return "high"
        elif self.hands_observed >= 8:
            return "medium"
        elif self.hands_observed >= 3:
            return "low"
        return "unknown"

    def classify(self, cfg: Config) -> str:
        if self.hands_observed < cfg.style_min_hands:
            return "unknown"
        vpip = self.stat("vpip")
        pfr = self.stat("pfr")
        if vpip > cfg.maniac_vpip_threshold and pfr > cfg.maniac_pfr_threshold:
            return "maniac"
        if vpip < cfg.nit_vpip_threshold and pfr < cfg.nit_pfr_threshold:
            return "nit"
        if pfr >= cfg.aggressive_pfr_threshold:
            return "aggressive"
        if vpip >= cfg.station_vpip_threshold and pfr <= cfg.station_pfr_threshold:
            return "station"
        return "regular"


class OpponentModel:
    """Tracks behavioral profiles for all opponents across the match.

    refresh() processes completed hands from match_action_log.
    Profile lookups return OpponentProfile or None for unknown opponents.
    """

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.profiles: Dict[str, OpponentProfile] = defaultdict(
            lambda: OpponentProfile(prior_scale=cfg.prior_weight / 20.0)
        )
        self.processed_hands: set = set()

    def refresh(self, ctx):
        current_hand = _parse_hand_number(ctx.state.get("hand_id", ""))
        if current_hand is None:
            return
        grouped: Dict[int, List[dict]] = defaultdict(list)
        for entry in ctx.match_action_log:
            hn = entry.get("hand_num")
            if isinstance(hn, int) and hn < current_hand:
                grouped[hn].append(entry)
        for hand_num, entries in grouped.items():
            if hand_num in self.processed_hands:
                continue
            self._consume_completed_hand(entries, ctx.hero_id)
            self.processed_hands.add(hand_num)

    def _consume_completed_hand(self, entries, hero_id):
        """Process one completed hand: record vpip, pfr, threebet, fold_to_X.

        5.0: Every opponent records a vpip observation and a pfr observation
        per hand. Fold = negative. Call/Raise/All-in = vpip positive.
        Raise/All-in = pfr positive.

        P1-8 Fix: fold_to_open and fold_to_3bet use separate opportunity gates.
        - fold_to_open: facing >= 1 prior raise
        - threebet / fold_to_3bet: facing >= 2 prior raises (a 3bet situation)
        """
        first_action: Dict[str, dict] = {}
        raise_count = 0
        faced_open: Dict[str, bool] = {}   # P1-8: >= 1 raise
        faced_3bet: Dict[str, bool] = {}   # P1-8: >= 2 raises

        for entry in entries:
            bot_id = entry.get("bot_id")
            action = entry.get("action")
            if not bot_id or bot_id == hero_id:
                if action in ("raise", "all_in"):
                    raise_count += 1
                continue

            if bot_id not in first_action:
                first_action[bot_id] = entry
                faced_open[bot_id] = raise_count >= 1
                faced_3bet[bot_id] = raise_count >= 2

            if action in ("raise", "all_in"):
                raise_count += 1

        for bot_id, entry in first_action.items():
            profile = self.profiles[bot_id]
            action = entry.get("action")
            profile.hands_observed += 1

            # vpip: positive for voluntary money in pot
            profile.observe("vpip", action in ("call", "raise", "all_in"))

            # pfr: positive for raise/all_in as first action
            profile.observe("pfr", action in ("raise", "all_in"))

            # P1-8 Fix: fold_to_open — only when facing >= 1 raise
            if faced_open.get(bot_id, False):
                if action == "fold":
                    profile.observe("fold_to_open", True)
                else:
                    profile.observe("fold_to_open", False)

            # P1 fix: threebet — opponent reraises when facing an open (>=1 raise)
            # Record BOTH positive and negative observations
            if faced_open.get(bot_id, False):
                was_threebet = action in ("raise", "all_in")
                profile.observe("threebet", was_threebet)

            # fold_to_3bet — opponent folds when facing a 3bet (>=2 raises)
            if faced_3bet.get(bot_id, False):
                was_fold = action == "fold"
                profile.observe("fold_to_3bet", was_fold)

    def profile(self, bot_id) -> Optional[OpponentProfile]:
        return self.profiles.get(bot_id) if bot_id else None

    def signals(self, bot_id) -> dict:
        p = self.profile(bot_id)
        if p is None:
            return _default_signals()
        return p.signals(self.cfg)

    def classify(self, bot_id) -> str:
        p = self.profile(bot_id)
        if p is None:
            return "unknown"
        return p.classify(self.cfg)

    def confidence(self, bot_id) -> str:
        p = self.profile(bot_id)
        if p is None:
            return "unknown"
        return p.confidence()


def _default_signals():
    return {
        "vpip": 0.30, "pfr": 0.20, "threebet": 0.10,
        "fold_to_open": 0.50, "fold_to_3bet": 0.60,
        "fold_to_cbet": 0.50, "fold_to_2nd_barrel": 0.50,
        "fold_to_3rd_barrel": 0.40,
        "check_raise": 0.05, "donk": 0.05,
        "postflop_aggression": 0.50, "raise_when_faced": 0.10,
        "avg_bet_size": 0.55, "hands": 0,
    }


def _parse_hand_number(hand_id):
    marker = hand_id.rsplit("_h", 1)
    if len(marker) != 2:
        return None
    try:
        return int(marker[1])
    except ValueError:
        return None
