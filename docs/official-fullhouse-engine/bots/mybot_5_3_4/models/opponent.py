"""OpponentModel: Bayesian behavioral profiles with confidence scoring.

5.3.0: Expanded from 5 preflop-only stats to 11 stats including postflop dimensions.
Ports pav7.9's BehaviouralProfile: texture-aware fold-to-cbet, barrel folds,
donk/check_raise tracking, re-raise frequency, bet sizing, WTSD strength.

5.3.3: Per-position VPIP/PFR tracking. LP = CO+BTN (steal positions),
EP = UTG+MP+Blinds. Detects position-exploitative opponents where
LP PFR >> EP PFR.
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
        # Preflop
        "vpip":            (6, 14),
        "pfr":             (4, 16),
        "threebet":        (2, 18),
        "fold_to_open":    (10, 10),
        "fold_to_3bet":    (12, 8),
        # Postflop — 5.3.0
        "fold_to_cbet_dry":   (12, 8),    # 60% prior
        "fold_to_cbet_wet":   (8, 12),    # 40% prior
        "fold_to_2nd_barrel": (10, 10),   # 50% prior
        "fold_to_3rd_barrel": (8, 12),    # 40% prior
        "donk":               (1, 19),    # 5% prior
        "check_raise":        (1, 19),    # 5% prior
    }

    def __init__(self, prior_scale: float = 0.4):
        self.n_obs = {k: 0 for k in self.PRIORS}
        self.n_pos = {k: 0 for k in self.PRIORS}
        self.prior_scale = prior_scale
        self.hands_observed = 0

        # 5.3.0: Postflop raw tracking (not Bayesian — raw counts for derived stats)
        self.postflop_bets_raises = 0
        self.postflop_calls = 0
        self.faced_bet_postflop = 0
        self.raised_when_faced_postflop = 0
        self.bet_size_pcts: list = []
        self.showdown_ranks: list = []

        # 5.3.3: Per-position VPIP/PFR (LP = CO+BTN steal positions)
        self.lp_vpip_obs = 0
        self.lp_vpip_pos = 0
        self.lp_pfr_obs = 0
        self.lp_pfr_pos = 0
        self.ep_vpip_obs = 0
        self.ep_vpip_pos = 0
        self.ep_pfr_obs = 0
        self.ep_pfr_pos = 0

    @property
    def aggression_factor(self) -> float:
        if self.postflop_calls == 0:
            return 1.0
        return self.postflop_bets_raises / max(self.postflop_calls, 1)

    @property
    def wtsd_strength(self) -> float:
        if not self.showdown_ranks:
            return 0.5
        return sum(self.showdown_ranks) / max(len(self.showdown_ranks), 1)

    @property
    def mean_bet_pct_pot(self) -> float:
        if not self.bet_size_pcts:
            return 0.66
        return sum(self.bet_size_pcts) / max(len(self.bet_size_pcts), 1)

    @property
    def re_raise_freq(self) -> float:
        """Laplace-smoothed postflop re-raise frequency."""
        fb = self.faced_bet_postflop
        rwf = self.raised_when_faced_postflop
        return (rwf + 3.0) / (fb + 20.0)

    @property
    def raise_when_faced_pct(self) -> float:
        """Raw re-raise frequency when facing a bet postflop."""
        if self.faced_bet_postflop == 0:
            return 0.0
        return self.raised_when_faced_postflop / self.faced_bet_postflop

    # 5.3.3: Per-position PFR (Laplace-smoothed)
    @property
    def lp_pfr(self) -> float:
        return (self.lp_pfr_pos + 2.0) / max(self.lp_pfr_obs + 10.0, 1)

    @property
    def ep_pfr(self) -> float:
        return (self.ep_pfr_pos + 2.0) / max(self.ep_pfr_obs + 10.0, 1)

    @property
    def lp_vpip(self) -> float:
        return (self.lp_vpip_pos + 3.0) / max(self.lp_vpip_obs + 10.0, 1)

    @property
    def ep_vpip(self) -> float:
        return (self.ep_vpip_pos + 3.0) / max(self.ep_vpip_obs + 10.0, 1)

    @property
    def is_positional(self) -> bool:
        """True if LP PFR is significantly higher than EP PFR (>=0.15 gap)."""
        if self.lp_pfr_obs < 3 or self.ep_pfr_obs < 3:
            return False
        return (self.lp_pfr - self.ep_pfr) >= 0.15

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
        """Return opponent signal dictionary with live-tracked postflop stats."""
        vpip_pct = self.stat("vpip")
        pfr_pct = self.stat("pfr")
        return {
            # Preflop (unchanged)
            "vpip": vpip_pct,
            "pfr": pfr_pct,
            "threebet": self.stat("threebet"),
            "fold_to_open": self.stat("fold_to_open"),
            "fold_to_3bet": self.stat("fold_to_3bet"),
            # Postflop — 5.3.0: live-tracked from match_action_log
            "fold_to_cbet": self.stat("fold_to_cbet_dry"),  # backwards-compat key
            "fold_to_cbet_dry": self.stat("fold_to_cbet_dry"),
            "fold_to_cbet_wet": self.stat("fold_to_cbet_wet"),
            "fold_to_2nd_barrel": self.stat("fold_to_2nd_barrel"),
            "fold_to_3rd_barrel": self.stat("fold_to_3rd_barrel"),
            "check_raise": self.stat("check_raise"),
            "donk": self.stat("donk"),
            "postflop_aggression": self.aggression_factor,
            "raise_when_faced": self.raise_when_faced_pct,
            "re_raise_freq": self.re_raise_freq,
            "avg_bet_size": self.mean_bet_pct_pot,
            "wtsd_strength": self.wtsd_strength,
            "hands": self.hands_observed,
            # 5.3.3: Per-position stats
            "lp_pfr": self.lp_pfr,
            "ep_pfr": self.ep_pfr,
            "lp_vpip": self.lp_vpip,
            "ep_vpip": self.ep_vpip,
            "is_positional": self.is_positional,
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

    # 5.3.0: Raw-frequency classifiers (pav7.9-style — uses raw counts, not Bayesian)
    def is_maniac_raw(self, cfg: Config) -> bool:
        if self.n_obs["vpip"] < cfg.maniac_min_sample:
            return False
        raw_vpip = self.n_pos["vpip"] / self.n_obs["vpip"]
        raw_pfr = self.n_pos["pfr"] / max(self.n_obs["pfr"], 1)
        return raw_vpip > cfg.maniac_vpip_threshold and raw_pfr > cfg.maniac_pfr_threshold

    def is_station_raw(self, cfg: Config) -> bool:
        if self.n_obs["vpip"] < cfg.station_min_sample:
            return False
        raw_vpip = self.n_pos["vpip"] / self.n_obs["vpip"]
        raw_pfr = self.n_pos["pfr"] / max(self.n_obs["pfr"], 1)
        return raw_vpip > cfg.station_vpip_threshold and raw_pfr < cfg.station_pfr_threshold

    def is_unknown(self, cfg: Config) -> bool:
        return self.hands_observed < cfg.cold_start_threshold_hands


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

    @staticmethod
    def _board_texture(board_cards: list) -> str:
        """Heuristic board texture classification for cbet stat tracking."""
        if not board_cards or len(board_cards) < 3:
            return "dry"
        ranks = [c[0] for c in board_cards if c]
        suits = [c[1] for c in board_cards if c and len(c) > 1]
        if len(ranks) < 3:
            return "dry"
        paired = len(set(ranks)) < len(ranks)
        suited = len(set(suits)) <= 2  # monotone or two-tone
        connected = any(
            abs("23456789TJQKA".index(ranks[i]) - "23456789TJQKA".index(ranks[j])) <= 2
            for i in range(len(ranks)) for j in range(i + 1, len(ranks))
        )
        if suited or connected or paired:
            return "wet"
        return "dry"

    def _consume_completed_hand(self, entries, hero_id):
        """Process one completed hand: preflop + postflop opponent stat tracking.

        5.3.0: Extended to track postflop stats via sequential state machine
        through ALL entries (interleaved across players), correctly tracking
        last_bettor across opponents for donk/check-raise/barrel-fold detection.
        """
        if not entries:
            return

        # Collect board cards for texture
        board_cards = []
        for entry in entries:
            board = entry.get("board")
            if board:
                board_cards = board

        flop_texture = OpponentModel._board_texture(board_cards[:3]) if len(board_cards) >= 3 else "dry"

        # Sequential pass: track global state across all players
        pf_first_action = set()    # set of bot_ids who've acted preflop
        pf_aggressor = None        # last preflop raiser
        last_bettor = None         # last raiser on current street
        current_street = None      # track street changes

        # Per-opponent: track whether we've already incremented hands_observed
        hands_counted: set = set()

        # 5.3.3: Detect dealer seat from blind posts for per-position tracking.
        # SB = (dealer + 1) % n, BB = (dealer + 2) % n.
        n_players = len({e.get("bot_id") for e in entries if e.get("bot_id")})
        if n_players < 2:
            n_players = 6
        dealer_seat = _detect_dealer(entries, n_players)

        for entry in entries:
            bot_id = entry.get("bot_id")
            action = entry.get("action")
            entry_street = entry.get("street", "")
            pot = entry.get("pot", 0)
            amount = entry.get("amount", 0)

            if not bot_id or not action:
                continue

            # Street change resets last_bettor
            if entry_street and entry_street != current_street:
                current_street = entry_street
                if entry_street != "preflop":
                    last_bettor = None

            if bot_id == hero_id:
                if action in ("raise", "all_in"):
                    if entry_street == "preflop":
                        pf_aggressor = hero_id
                    last_bettor = hero_id
                continue

            # Opponent action
            profile = self.profiles[bot_id]

            # Count hand per opponent once per completed hand
            if bot_id not in hands_counted:
                hands_counted.add(bot_id)
                profile.hands_observed += 1

            # Bet sizing: record for all streets
            if action in ("raise", "all_in") and pot > 0:
                profile.bet_size_pcts.append(amount / pot)

            if entry_street == "preflop":
                # Preflop stat tracking (unchanged 5-stat logic)
                is_first = bot_id not in pf_first_action
                if is_first:
                    pf_first_action.add(bot_id)
                    profile.observe("vpip", action != "fold")
                    if action in ("raise", "all_in"):
                        profile.observe("pfr", True)
                        pf_aggressor = bot_id
                        last_bettor = bot_id
                    else:
                        profile.observe("pfr", False)

                    # 5.3.3: Per-position VPIP/PFR tracking
                    seat = entry.get("seat")
                    is_lp = _is_late_position(seat, dealer_seat, n_players)
                    if is_lp:
                        profile.lp_vpip_obs += 1
                        if action != "fold":
                            profile.lp_vpip_pos += 1
                        profile.lp_pfr_obs += 1
                        if action in ("raise", "all_in"):
                            profile.lp_pfr_pos += 1
                    else:
                        profile.ep_vpip_obs += 1
                        if action != "fold":
                            profile.ep_vpip_pos += 1
                        profile.ep_pfr_obs += 1
                        if action in ("raise", "all_in"):
                            profile.ep_pfr_pos += 1
                    # fold_to_open / threebet at first_rc == 1
                    # (raise count handling: we detect from action context)
                else:
                    if action in ("raise", "all_in"):
                        profile.observe("threebet", True)
                        pf_aggressor = bot_id
                        last_bettor = bot_id
                    elif action == "fold" and last_bettor is not None:
                        profile.observe("fold_to_3bet", True)
                    elif action == "call" and last_bettor is not None:
                        profile.observe("fold_to_3bet", False)

            else:
                # --- Postflop stat tracking (5.3.0) ---
                rf_facing = last_bettor is not None

                # Aggression tracking
                if action in ("raise", "all_in"):
                    profile.postflop_bets_raises += 1
                elif action == "call":
                    profile.postflop_calls += 1

                # Re-raise frequency: any non-check action when facing a bet
                if rf_facing and action in ("raise", "all_in", "call", "fold"):
                    profile.faced_bet_postflop += 1
                    if action in ("raise", "all_in"):
                        profile.raised_when_faced_postflop += 1

                # Donk / check-raise
                if action in ("raise", "all_in"):
                    if not rf_facing:
                        # Donk: raising when no one has bet this street, and not the PF aggressor
                        if bot_id != pf_aggressor and pf_aggressor is not None:
                            profile.observe("donk", True)
                    else:
                        # Check-raise: raising when someone else already bet
                        profile.observe("check_raise", True)

                # Fold/Call to barrels: facing a bet FROM the pf_aggressor
                if rf_facing and last_bettor == pf_aggressor:
                    is_fold = (action == "fold")
                    if entry_street == "flop":
                        stat = "fold_to_cbet_dry" if flop_texture == "dry" else "fold_to_cbet_wet"
                        profile.observe(stat, is_fold)
                    elif entry_street == "turn":
                        profile.observe("fold_to_2nd_barrel", is_fold)
                    elif entry_street == "river":
                        profile.observe("fold_to_3rd_barrel", is_fold)

                # Update last_bettor
                if action in ("raise", "all_in"):
                    last_bettor = bot_id

        # --- Showdown detection ---
        for entry in entries:
            if entry.get("type") == "showdown":
                try:
                    revealed = entry.get("revealed_cards", {})
                    for opp_id, hole in revealed.items():
                        if opp_id != hero_id and opp_id in self.profiles and len(hole) == 2:
                            import eval7 as _eval7
                            eval7_board = [_eval7.Card(c) for c in board_cards if c]
                            eval7_hole = [_eval7.Card(c) for c in hole]
                            score = _eval7.evaluate(eval7_hole + eval7_board)
                            normalized = score / 7462.0
                            self.profiles[opp_id].showdown_ranks.append(normalized)
                except Exception:
                    pass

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

    # 5.3.0: Active-opponent query helpers (pav7.9-style)
    def any_active_unknown(self, ctx) -> bool:
        for seat_info in ctx.state.get("players", []):
            if seat_info.get("seat") == ctx.hero_seat:
                continue
            if seat_info.get("is_folded"):
                continue
            bot_id = seat_info.get("bot_id")
            if bot_id and self.profile(bot_id):
                if self.profile(bot_id).is_unknown(self.cfg):
                    return True
            elif bot_id:
                return True  # never seen this opponent
        return False

    def any_active_maniac(self, ctx) -> bool:
        for seat_info in ctx.state.get("players", []):
            if seat_info.get("seat") == ctx.hero_seat:
                continue
            if seat_info.get("is_folded"):
                continue
            bot_id = seat_info.get("bot_id")
            if bot_id and self.profile(bot_id):
                if self.profile(bot_id).is_maniac_raw(self.cfg):
                    return True
        return False

    def any_cold_start_opponent(self, ctx) -> bool:
        """True if any active opponent has < cold_start_caution_min_hands observed."""
        for seat_info in ctx.state.get("players", []):
            if seat_info.get("seat") == ctx.hero_seat:
                continue
            if seat_info.get("is_folded"):
                continue
            bot_id = seat_info.get("bot_id")
            if bot_id:
                prof = self.profile(bot_id)
                if prof and prof.hands_observed < self.cfg.cold_start_caution_min_hands:
                    return True
                elif not prof:
                    return True
        return False


def _default_signals():
    return {
        "vpip": 0.30, "pfr": 0.20, "threebet": 0.10,
        "fold_to_open": 0.50, "fold_to_3bet": 0.60,
        "fold_to_cbet": 0.50, "fold_to_cbet_dry": 0.60,
        "fold_to_cbet_wet": 0.40, "fold_to_2nd_barrel": 0.50,
        "fold_to_3rd_barrel": 0.40,
        "check_raise": 0.05, "donk": 0.05,
        "postflop_aggression": 1.0, "raise_when_faced": 0.10,
        "re_raise_freq": 0.15, "avg_bet_size": 0.66,
        "wtsd_strength": 0.50, "hands": 0,
    }


def _parse_hand_number(hand_id):
    marker = hand_id.rsplit("_h", 1)
    if len(marker) != 2:
        return None
    try:
        return int(marker[1])
    except ValueError:
        return None


# 5.3.3: Position helpers for per-position stat tracking.
# LP = CO and BTN (steal positions). EP = UTG, MP, Blinds.
# In standard 6-max seat order: 0=BTN, 1=SB, 2=BB, 3=UTG, 4=MP, 5=CO
# LP seats relative to dealer: dealer_seat (BTN) and (dealer_seat - 1 + n) % n (CO)

def _detect_dealer(entries: list, n_players: int) -> int:
    """Detect dealer seat from small blind post. SB = (dealer + 1) % n."""
    for entry in entries:
        if entry.get("action") == "small_blind":
            sb_seat = entry.get("seat")
            if sb_seat is not None:
                return (sb_seat - 1 + n_players) % n_players
    return 0  # fallback: assume dealer at seat 0


def _is_late_position(seat, dealer_seat: int, n_players: int) -> bool:
    """True if seat is CO or BTN (late/steal position)."""
    if seat is None:
        return False
    btn = dealer_seat
    co = (dealer_seat - 1 + n_players) % n_players
    return seat in (btn, co)
