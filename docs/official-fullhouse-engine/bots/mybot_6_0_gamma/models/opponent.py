"""Opponent Profiler: anti_balanced_v1-style match_action_log scanning.

6.0 Gamma: every decision, rescan match_action_log for the primary opponent.
No persistent state, no Bayesian priors, no dedup bugs. Raw counts only.

Tracks 4 raw all-street counts + VPIP/PFR opportunities for preflop adaptation.
"""

from config import Config


class OpponentProfile:
    """Per-opponent stats from match_action_log scanning.

    All-street aggregation (anti_balanced_v1 style): raises/calls/folds/allins
    are counted across ALL streets, giving richer data faster.
    """

    def __init__(self):
        self.raises: int = 0
        self.calls: int = 0
        self.folds: int = 0
        self.allins: int = 0
        # VPIP/PFR for preflop adaptation (5.2.7 MVP)
        self.vpip_opps: int = 0
        self.vpip_active: int = 0
        self.pfr_opps: int = 0
        self.pfr_active: int = 0

    @property
    def total(self):
        return self.raises + self.calls + self.folds + self.allins

    @property
    def aggression(self):
        return (self.raises + self.allins) / max(1, self.total)

    @property
    def call_rate(self):
        return self.calls / max(1, self.total)

    @property
    def fold_rate(self):
        return self.folds / max(1, self.total)

    @property
    def allin_rate(self):
        return self.allins / max(1, self.total)

    @property
    def vpip(self):
        return self.vpip_active / max(1, self.vpip_opps)

    @property
    def pfr(self):
        return self.pfr_active / max(1, self.pfr_opps)

    @property
    def intensity(self):
        """Step 2 ready: 0→1 gradient based on data quantity."""
        return min(1.0, self.total / 40.0)

    # ── 4 discrete flags (anti_balanced_v1 exact thresholds) ──
    @property
    def is_loose_aggro(self):
        return self.total >= 8 and (
            self.aggression >= 0.42 or self.allin_rate >= 0.08
        )

    @property
    def is_passive(self):
        return self.total >= 8 and self.aggression <= 0.15

    @property
    def is_calling_station(self):
        return self.total >= 8 and (
            self.call_rate >= 0.38 and self.fold_rate <= 0.24
        )

    @property
    def is_overfolder(self):
        return self.total >= 8 and (
            self.fold_rate >= 0.42 and self.call_rate <= 0.30
        )

    def signals(self):
        return {
            "total": self.total, "aggression": self.aggression,
            "call_rate": self.call_rate, "fold_rate": self.fold_rate,
            "allin_rate": self.allin_rate,
            "vpip": self.vpip, "pfr": self.pfr,
            "intensity": self.intensity,
            "is_loose_aggro": self.is_loose_aggro,
            "is_passive": self.is_passive,
            "is_calling_station": self.is_calling_station,
            "is_overfolder": self.is_overfolder,
        }


def scan_opponent(state, bot_id):
    """Scan match_action_log for a specific opponent. Returns OpponentProfile.

    anti_balanced_v1 style: every decision rescans the full log.
    No persistence, no dedup — always fresh, always correct.
    """
    profile = OpponentProfile()
    if not bot_id:
        return profile

    action_log = state.get("match_action_log", [])
    if not action_log:
        return profile

    pf_first_done = False  # track VPIP/PFR on first preflop action only

    for entry in action_log:
        if entry.get("bot_id") != bot_id:
            continue

        action = entry.get("action", "")
        street = entry.get("street", "")

        # All-street raw counts
        if action in ("raise",):
            profile.raises += 1
        elif action == "all_in":
            profile.allins += 1
            profile.raises += 1  # all_in counts as raise too
        elif action == "call":
            profile.calls += 1
        elif action == "fold":
            profile.folds += 1
        else:
            continue  # check, blind posts etc — don't count

        # VPIP/PFR: first preflop action per opponent
        if street == "preflop" and action in ("raise", "all_in", "call", "fold"):
            profile.vpip_opps += 1
            profile.pfr_opps += 1
            if action != "fold":
                profile.vpip_active += 1
            if action in ("raise", "all_in"):
                profile.pfr_active += 1

    return profile


def scan_primary(state, hero_seat, hero_id):
    """Find the primary opponent and scan their stats.

    Priority: last aggressor > first active opponent.
    Returns (bot_id, OpponentProfile).
    """
    players = state.get("players", [])
    action_log = state.get("action_log", [])

    # Find last aggressor
    last_agg_id = None
    for entry in reversed(action_log):
        if entry.get("action") in ("raise", "all_in"):
            sid = entry.get("seat")
            if sid is not None and sid != hero_seat:
                for p in players:
                    if int(p.get("seat", -1)) == sid and not p.get("is_folded", False):
                        last_agg_id = p.get("bot_id")
                        break
                if last_agg_id:
                    break

    if last_agg_id:
        return last_agg_id, scan_opponent(state, last_agg_id)

    # Fallback: first active opponent
    for p in players:
        sid = int(p.get("seat", -1))
        if sid == hero_seat or p.get("is_folded", False):
            continue
        bot_id = p.get("bot_id")
        if bot_id:
            return bot_id, scan_opponent(state, bot_id)

    return None, OpponentProfile()
