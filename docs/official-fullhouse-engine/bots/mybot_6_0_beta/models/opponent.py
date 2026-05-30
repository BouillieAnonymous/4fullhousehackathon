"""OpponentModel: full-stat tracking with confidence-gated exploit flags.

Tracks as much data as possible from match_action_log. Current exploit
layer uses only preflop aggregation. Postflop and positional data are
collected for future extensions.

Design: raw counts only — no Bayesian priors. The #1 bot (anti_balanced_v1)
uses raw counts and achieves +155k. Simple beats sophisticated here.
"""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class OpponentProfile:
    """Full-stat opponent profile. Current exploit layer uses ~7 fields."""

    # ── Currently used (anti_balanced_v1 core) ──
    hands: int = 0
    pf_raises: int = 0       # preflop raises (incl all-in)
    pf_calls: int = 0        # preflop calls
    pf_folds: int = 0        # preflop folds
    pf_allins: int = 0       # preflop all-ins (tracked separately!)

    # ── 5.2.7 stats (PFR-adaptive call widen needs these) ──
    vpip_opps: int = 0       # VPIP opportunities
    vpip_active: int = 0     # VPIP active (did not fold)
    pfr_opps: int = 0        # PFR opportunities
    pfr_active: int = 0      # PFR active (raised)
    threebet_opps: int = 0   # 3bet opportunities
    threebet_active: int = 0
    fold_to_open_opps: int = 0
    fold_to_open_active: int = 0
    fold_to_3bet_opps: int = 0
    fold_to_3bet_active: int = 0

    # ── Postflop tracking (future use) ──
    postflop_actions: int = 0
    postflop_bets: int = 0
    postflop_calls: int = 0
    postflop_folds: int = 0

    # ── Texture-aware postflop (future use) ──
    faced_cbet_dry: int = 0
    fold_to_cbet_dry: int = 0
    faced_cbet_wet: int = 0
    fold_to_cbet_wet: int = 0

    # ── Per-position (future use) ──
    lp_actions: int = 0      # CO/BTN
    lp_raises: int = 0
    ep_actions: int = 0      # UTG/MP/blinds
    ep_raises: int = 0

    # ── Aggregation ──
    @property
    def pf_total(self):
        return self.pf_raises + self.pf_calls + self.pf_folds

    @property
    def aggression(self):
        return (self.pf_raises + self.pf_allins) / max(1, self.pf_total)

    # ── All-street aggregation (anti_balanced_v1 style) ──
    @property
    def all_total(self):
        return self.pf_raises + self.pf_calls + self.pf_folds + self.postflop_bets + self.postflop_calls + self.postflop_folds

    @property
    def all_aggression(self):
        total_bets = self.pf_raises + self.pf_allins + self.postflop_bets
        return total_bets / max(1, self.all_total)

    @property
    def call_rate(self):
        return (self.pf_calls + self.postflop_calls) / max(1, self.all_total)

    @property
    def fold_rate(self):
        return (self.pf_folds + self.postflop_folds) / max(1, self.all_total)

    @property
    def allin_rate(self):
        return self.pf_allins / max(1, self.all_total)

    @property
    def vpip(self):
        return self.vpip_active / max(1, self.vpip_opps)

    @property
    def pfr(self):
        return self.pfr_active / max(1, self.pfr_opps)

    @property
    def threebet(self):
        return self.threebet_active / max(1, self.threebet_opps)

    @property
    def confidence(self):
        return min(1.0, self.all_total / 40.0)

    # ── Exploit flags (anti_balanced_v1 exact logic, all-street stats) ──
    @property
    def is_loose_aggro(self):
        return self.all_total >= 8 and (
            self.all_aggression >= 0.42 or self.allin_rate >= 0.08
        )

    @property
    def is_passive(self):
        return self.all_total >= 8 and self.all_aggression <= 0.15

    @property
    def is_calling_station(self):
        return self.all_total >= 8 and (
            self.call_rate >= 0.38 and self.fold_rate <= 0.24
        )

    @property
    def is_overfolder(self):
        return self.all_total >= 8 and (
            self.fold_rate >= 0.42 and self.call_rate <= 0.30
        )

    def signals(self):
        """Return dict for downstream consumers."""
        return {
            "hands": self.hands,
            "pf_total": self.pf_total,
            "aggression": self.aggression,
            "call_rate": self.call_rate,
            "fold_rate": self.fold_rate,
            "allin_rate": self.allin_rate,
            "vpip": self.vpip,
            "pfr": self.pfr,
            "threebet": self.threebet,
            "confidence": self.confidence,
            "is_loose_aggro": self.is_loose_aggro,
            "is_passive": self.is_passive,
            "is_calling_station": self.is_calling_station,
            "is_overfolder": self.is_overfolder,
        }


class OpponentModel:
    """Tracks all opponents across the match via match_action_log."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.profiles: Dict[str, OpponentProfile] = defaultdict(OpponentProfile)
        self.processed_hands: set = set()
        self._last_hand_id = None

    def refresh(self, ctx):
        """Scan match_action_log for newly completed hands. Update all profiles."""
        current_hand = _parse_hand_number(ctx.state.get("hand_id", ""))
        if current_hand is None:
            return

        grouped = defaultdict(list)
        for entry in ctx.match_action_log:
            hn = entry.get("hand_num")
            if isinstance(hn, int) and hn < current_hand:
                grouped[hn].append(entry)

        for hand_num, entries in grouped.items():
            if hand_num in self.processed_hands:
                continue
            self._consume_hand(entries, ctx)
            self.processed_hands.add(hand_num)

    def _consume_hand(self, entries, ctx):
        """Process one completed hand's action log."""
        if not entries:
            return

        hero_id = ctx.hero_id
        pf_first_act = set()
        last_aggressor = None
        board_cards = []
        current_street = None

        for entry in entries:
            # Collect board cards
            board = entry.get("board")
            if board:
                board_cards = board

        flop_texture = _board_texture(board_cards[:3]) if len(board_cards) >= 3 else "dry"
        hands_counted = set()

        # Detect dealer for position tracking
        n_players = len({e.get("bot_id") for e in entries if e.get("bot_id")})
        if n_players < 2:
            n_players = 6
        dealer_seat = _detect_dealer(entries, n_players)

        for entry in entries:
            bot_id = entry.get("bot_id")
            action = entry.get("action")
            entry_street = entry.get("street", "")

            if not bot_id or not action or bot_id == hero_id:
                if action in ("raise", "all_in"):
                    last_aggressor = hero_id
                continue

            profile = self.profiles[bot_id]

            # Count hand
            if bot_id not in hands_counted:
                hands_counted.add(bot_id)
                profile.hands += 1

            # Street change
            if entry_street and entry_street != current_street:
                current_street = entry_street
                if entry_street != "preflop":
                    last_aggressor = None

            if entry_street == "preflop":
                is_first = bot_id not in pf_first_act
                if is_first:
                    pf_first_act.add(bot_id)
                    profile.vpip_opps += 1
                    profile.pfr_opps += 1
                    if action != "fold":
                        profile.vpip_active += 1
                    if action in ("raise", "all_in"):
                        profile.pfr_active += 1
                        last_aggressor = bot_id

                    # Raw counts
                    if action in ("raise", "all_in"):
                        profile.pf_raises += 1
                        if action == "all_in":
                            profile.pf_allins += 1
                    elif action == "call":
                        profile.pf_calls += 1
                    elif action == "fold":
                        profile.pf_folds += 1

                    # Position tracking
                    seat = entry.get("seat")
                    is_lp = _is_late_position(seat, dealer_seat, n_players)
                    if is_lp:
                        profile.lp_actions += 1
                        if action in ("raise", "all_in"):
                            profile.lp_raises += 1
                    else:
                        profile.ep_actions += 1
                        if action in ("raise", "all_in"):
                            profile.ep_raises += 1
                else:
                    # Not first preflop action
                    if action in ("raise", "all_in"):
                        profile.threebet_opps += 1
                        profile.threebet_active += 1
                        last_aggressor = bot_id
                    elif action == "fold":
                        if last_aggressor is not None:
                            profile.fold_to_3bet_opps += 1
                            profile.fold_to_3bet_active += 1

            else:
                # Postflop
                profile.postflop_actions += 1
                if action in ("raise", "all_in"):
                    profile.postflop_bets += 1
                elif action == "call":
                    profile.postflop_calls += 1
                elif action == "fold":
                    profile.postflop_folds += 1

                # Texture-aware cbet tracking
                if last_aggressor is not None and action in ("call", "fold", "raise", "all_in"):
                    if entry_street == "flop":
                        if flop_texture == "dry":
                            profile.faced_cbet_dry += 1
                            if action == "fold":
                                profile.fold_to_cbet_dry += 1
                        else:
                            profile.faced_cbet_wet += 1
                            if action == "fold":
                                profile.fold_to_cbet_wet += 1

            # Update last aggressor
            if action in ("raise", "all_in") and bot_id != hero_id:
                last_aggressor = bot_id

    def get_profile(self, bot_id) -> Optional[OpponentProfile]:
        return self.profiles.get(bot_id) if bot_id else None

    def get_primary_profile(self, ctx) -> Optional[OpponentProfile]:
        """Get the primary opponent's profile for the current decision."""
        target_id = ctx.last_aggressor_id
        if not target_id:
            # Fall back to any active opponent
            for p in ctx.players:
                sid = int(p.get("seat", -1))
                if sid != ctx.hero_seat and not p.get("is_folded", False):
                    target_id = p.get("bot_id")
                    break
        return self.get_profile(target_id)


def _parse_hand_number(hand_id):
    marker = hand_id.rsplit("_h", 1)
    if len(marker) != 2:
        return None
    try:
        return int(marker[1])
    except ValueError:
        return None


def _board_texture(board_cards):
    if not board_cards or len(board_cards) < 3:
        return "dry"
    ranks = [c[0] for c in board_cards if c]
    suits = [c[1] for c in board_cards if c and len(c) > 1]
    if len(ranks) < 3:
        return "dry"
    paired = len(set(ranks)) < len(ranks)
    suited = len(set(suits)) <= 2
    connected = any(
        abs("23456789TJQKA".index(ranks[i]) - "23456789TJQKA".index(ranks[j])) <= 2
        for i in range(len(ranks)) for j in range(i + 1, len(ranks))
    )
    if suited or connected or paired:
        return "wet"
    return "dry"


def _detect_dealer(entries, n_players):
    for entry in entries:
        if entry.get("action") == "small_blind":
            sb_seat = entry.get("seat")
            if sb_seat is not None:
                return (sb_seat - 1 + n_players) % n_players
    return 0


def _is_late_position(seat, dealer_seat, n_players):
    if seat is None:
        return False
    btn = dealer_seat
    co = (dealer_seat - 1 + n_players) % n_players
    return seat in (btn, co)
