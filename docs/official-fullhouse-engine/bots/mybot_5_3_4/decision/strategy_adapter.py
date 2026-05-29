"""StrategyAdapter: exploitative adjustments between EV and Risk layers.

5.3.0 additions:
- River MDF/V2B decision layer (Pav v7.9 decide_river)
- Barrel-folder exploit (adjust bluff freq vs cbet/2barrel/3barrel folders)
- Postflop aggression-aware call thresholds
- Cold-start caution integration
- Match standing modifier
"""

import math
from dataclasses import dataclass
from typing import List

from config import Config
from core.actions import ActionEvaluation


@dataclass
class StrategyAdjustment:
    """The result of strategy adaptation on a single action evaluation."""
    sizing_multiplier: float = 1.0
    frequency_multiplier: float = 1.0
    reason: str = ""
    action_downgraded: bool = False
    downgraded_action: str = ""


class StrategyAdapter:
    """Applies profile-based adjustments to action evaluations.

    Adjustments are conservative: only applied when profile confidence
    is medium or high, and never override the core EV structure.
    """

    def __init__(self, cfg: Config):
        self.cfg = cfg

    def adapt(self, evaluations: List[ActionEvaluation], signals: dict,
              ctx, situation=None) -> List[ActionEvaluation]:
        """Apply strategy adjustments to all evaluations.

        5.3.2: "regular" opponents skip exploitative adjustments entirely.
        Barrel exploit now gated on VPIP width to avoid bluffing into
        legitimately tight players.
        """
        hands = signals.get("hands", 0)

        # 5.3.0: Match standing modifier (applied regardless of style/hands)
        if self.cfg.enable_match_standing and situation is not None:
            self._apply_standing(evaluations, signals, situation)

        if not self.cfg.enable_freq_mods:
            return evaluations

        if hands < self.cfg.style_min_hands:
            return evaluations

        style = self._classify(signals)

        # 5.3.3: Positional opponent counter-strategy.
        # Detected when LP_PFR >> EP_PFR (>=0.15 gap). This means the
        # opponent opens wide from LP (steal) and tight from EP (value).
        # Counter: treat their LP opens as weak (defend wider), EP opens
        # as genuinely strong (fold more readily).
        if signals.get("is_positional"):
            for ev in evaluations:
                self._vs_positional(ev, signals)

        # 5.3.2: Barrel-folder exploit — only against opponents with
        # identifiable postflop fold leaks (wide VPIP but high fold-to-X).
        # Skip for "regular" and "unknown" to avoid noise.
        if style not in ("regular", "unknown"):
            for ev in evaluations:
                self._barrel_exploit(ev, signals)

        # 5.3.2: "regular" = balanced/no clear leak → skip style adjustments.
        # Applying exploitation to an unexploitable opponent adds noise,
        # which is purely -EV. Universal features (standing, cold-start,
        # aggression-call-widen) still apply.
        if style in ("unknown", "regular"):
            return evaluations

        for ev in evaluations:
            self._adjust_single(ev, style, signals, ctx)

        return evaluations

    # ── 5.3.3: Positional opponent counter-strategy ──────────────────
    def _vs_positional(self, ev: ActionEvaluation, signals: dict):
        """Counter position-exploitative opponents.

        Positional opponents open wide from LP (steal) and tight from EP.
        Counter: widen defense against LP opens (they're weak),
        exploit EP tightness (steal more when they're in BB/EP).
        """
        lp_pfr = signals.get("lp_pfr", 0.30)
        ep_pfr = signals.get("ep_pfr", 0.20)

        # Widen call range: LP opens are weak steals. +bonus × pot bonus.
        if ev.action_type == "call":
            ev.strategy_adjustment += self.cfg.ablation_positional_call_bonus
            ev.reasons.append("positional_defend_wider")

        # Exploit EP tightness: when opponent has very low EP PFR, they
        # fold too much from blinds/EP. We get more fold equity on raises.
        if ev.action_type == "raise" and ev.amount > 0:
            if ep_pfr < 0.20:
                ev._fold_mult = getattr(ev, '_fold_mult', 1.0) * 1.30
                ev.reasons.append("positional_exploit_tight_ep")
            elif ev.equity < 0.45:
                ev._fold_mult = getattr(ev, '_fold_mult', 1.0) * 1.20
                ev.reasons.append("positional_bluff_wider")

    def _adjust_single(self, ev: ActionEvaluation, style: str, signals: dict, ctx):
        """Apply style-specific adjustments to one evaluation."""
        amount = ev.amount
        reasons = ev.reasons

        if style == "station":
            self._vs_station(ev, amount, reasons, ctx)
        elif style == "nit":
            self._vs_nit(ev, signals, reasons, ctx)
        elif style == "aggressive":
            self._vs_aggressive(ev, reasons, ctx)
        elif style == "maniac":
            self._vs_maniac(ev, reasons, ctx)

    # ── 5.3.0: River MDF/V2B ──────────────────────────────────────
    def _river_mdf_v2b_adjust(self, ev: ActionEvaluation, signals: dict, ctx):
        """River-specific MDF defense + V2B-aware betting."""
        if ctx.street != "river":
            return
        pot = ctx.pot
        owed = ctx.owed

        # Facing a bet → MDF logic
        if ev.action_type == "call" and owed > 0 and self.cfg.enable_river_mdf:
            pot_before_bet = pot - owed
            bet_size = ctx.current_bet
            mdf = pot_before_bet / max(pot_before_bet + bet_size, 1)
            defend_fraction = mdf * self.cfg.river_mdf_aggression
            required_eq = 1.0 - defend_fraction
            if ev.equity >= required_eq:
                ev.strategy_adjustment += 0.05
                ev.reasons.append("river_mdf_defend")
            else:
                ev.strategy_adjustment -= 0.03
                ev.reasons.append("river_mdf_pass")

        # Initiating → V2B logic
        elif ev.action_type == "raise" and self.cfg.enable_river_v2b:
            eq = ev.equity
            # Strong value
            if eq >= self.cfg.river_value_strong_threshold:
                ev.amount = int(pot * self.cfg.river_value_strong_size)
                ev.strategy_adjustment += 0.06
                ev.reasons.append("river_v2b_strong_value")
            # Thin value
            elif eq >= self.cfg.river_value_thin_threshold:
                ev.amount = int(pot * self.cfg.river_value_thin_size)
                ev.strategy_adjustment += 0.02
                ev.reasons.append("river_v2b_thin_value")
            # Bluff candidate
            elif eq < 0.20:
                hero_features = getattr(ev, '_hero_features', None) or {}
                blockers = hero_features.get("blocker_features", []) if isinstance(hero_features, dict) else []
                has_blocker = any(b in str(blockers) for b in ('A', 'K', 'nut', 'high'))
                base_bluff_freq = 1.0 / (1.0 + self.cfg.river_v2b_half_pot)
                if has_blocker:
                    base_bluff_freq *= (1.0 + self.cfg.k_river_bluff_blocker)
                else:
                    base_bluff_freq *= (1.0 - self.cfg.k_river_bluff_blocker)
                ev.strategy_adjustment = ev.strategy_adjustment * max(0.0, min(1.0, base_bluff_freq))
                ev.reasons.append("river_v2b_bluff_freq")

    # ── 5.3.0: Barrel-folder exploit ───────────────────────────────
    def _barrel_exploit(self, ev: ActionEvaluation, signals: dict):
        """Adjust bluff/raise freq based on opponent's postflop fold patterns.

        5.3.2: Gated on VPIP width. A tight player (VPIP < 0.30) who folds
        to cbets is playing correctly from EP — don't bluff them more.
        Only exploit wide-VPIP opponents who see many flops then fold often.
        """
        if ev.action_type != "raise":
            return

        vpip = signals.get("vpip", 0.30)
        fold_to_cbet = signals.get("fold_to_cbet", 0.50)
        fold_to_2barrel = signals.get("fold_to_2nd_barrel", 0.50)
        fold_to_3barrel = signals.get("fold_to_3rd_barrel", 0.40)
        wtsd = signals.get("wtsd_strength", 0.50)

        # 5.3.2: Only exploit cbet folders if they're loose enough
        # that folding to cbets is a genuine leak (wide flop range → over-fold).
        is_loose = vpip > 0.30

        # High folder vs cbet + loose → bluff more
        if is_loose and fold_to_cbet > 0.60:
            ev._fold_mult = getattr(ev, '_fold_mult', 1.0) * (1.0 + self.cfg.k_bluff_vs_cbet_folder * self.cfg.ablation_barrel_exploit_scale)
            ev.reasons.append("exploit_cbet_folder")

        # High folder vs 2nd barrel + loose → bluff more on turn
        if is_loose and fold_to_2barrel > 0.55:
            ev._fold_mult = getattr(ev, '_fold_mult', 1.0) * (1.0 + self.cfg.k_bluff_vs_2barrel_folder * self.cfg.ablation_barrel_exploit_scale)

        # High folder vs 3rd barrel + loose → bluff more on river
        if is_loose and fold_to_3barrel > 0.55:
            ev._fold_mult = getattr(ev, '_fold_mult', 1.0) * (1.0 + self.cfg.k_bluff_vs_3barrel_folder * self.cfg.ablation_barrel_exploit_scale)

        # High WTSD strength → reduce bluffing (any opponent type)
        if wtsd > 0.60:
            ev._fold_mult = getattr(ev, '_fold_mult', 1.0) * (1.0 - self.cfg.k_bluff_vs_wtsd)
            ev.reasons.append("exploit_high_wtsd")
            ev.reasons.append("exploit_high_wtsd")

    # ── 5.3.0: Cold-start caution ──────────────────────────────────
    def _cold_start_caution(self, ev: ActionEvaluation, signals: dict, ctx):
        """Additive equity buffer when facing unknown opponents."""
        if not self.cfg.enable_cold_start_caution:
            return
        if ev.action_type != "call":
            return
        hands = signals.get("hands", 0)
        if hands >= self.cfg.cold_start_caution_min_hands:
            return
        # Tighten call threshold: effectively add equity requirement
        ev.strategy_adjustment -= self.cfg.cold_start_caution
        ev.reasons.append("cold_start_caution")

    # ── 5.3.0: Postflop aggression call threshold ──────────────────
    def _aggression_call_adjust(self, ev: ActionEvaluation, signals: dict):
        """Widen call ranges vs aggressive opponents."""
        if ev.action_type != "call":
            return
        aggr = signals.get("postflop_aggression", 1.0)
        if aggr > 1.5:
            ev.strategy_adjustment += self.cfg.k_call_threshold_vs_aggression * (aggr - 1.0)
            ev.reasons.append("aggression_call_widen")

    # ── 5.3.0: Match standing modifier ─────────────────────────────
    def _apply_standing(self, evaluations: List[ActionEvaluation],
                        signals: dict, situation):
        """Adjust frequencies based on cumulative match chip delta."""
        match_delta_bb = getattr(situation, 'match_delta_bb', 0.0)
        if abs(match_delta_bb) < 5:
            return
        st_mod = math.tanh(self.cfg.k_standing * match_delta_bb / (self.cfg.starting_stack / self.cfg.big_blind))
        for ev in evaluations:
            if ev.action_type == "call":
                call_mod = 1.0 - self.cfg.standing_alpha * st_mod
                ev.strategy_adjustment *= call_mod
            elif ev.action_type == "raise" and not ev.blocked:
                # Wider 3-bets when ahead, tighter 4-bets
                ev._standing_mod = st_mod

    def _vs_station(self, ev, amount, reasons, ctx):
        """Vs calling station: value bet bigger, bluff less.

        Uses _chip_mult marker so bot.py can re-apply after EV recompute.
        Sizing change is preserved through recompute_ev naturally.
        """
        if ev.action_type == "raise" and amount > 0:
            if ev.equity > 0.55:
                ev.amount = int(amount * self.cfg.k_value_size_vs_station)
                ev.strategy_adjustment = 0.05
                reasons.append("station_value_sizing_up")
            elif ev.equity < 0.35:
                ev._chip_mult = getattr(ev, '_chip_mult', 1.0) * 0.60
                ev.strategy_adjustment = -0.05
                reasons.append("station_reduce_bluff")

    def _vs_nit(self, ev, signals, reasons, ctx):
        """Vs nit: bluff more, steal more with small bets."""
        if ev.action_type == "raise" and ev.equity < 0.35:
            ev._fold_mult = getattr(ev, '_fold_mult', 1.0) * self.cfg.k_bluff_freq_vs_nit
            ev.strategy_adjustment = 0.03
            reasons.append("nit_bluff_freq_up")

    def _vs_aggressive(self, ev, reasons, ctx):
        """Vs aggressive: reduce bluffing, tighten calling."""
        if ev.action_type in ("raise", "all_in") and ev.equity < 0.40:
            ev._chip_mult = getattr(ev, '_chip_mult', 1.0) * self.cfg.k_fold_to_aggression
            ev.strategy_adjustment = -0.04
            reasons.append("aggressive_reduce_bluff")

    def _vs_maniac(self, ev, reasons, ctx):
        """Vs maniac: value bet bigger, call down lighter.

        Sizing change only. EV recompute happens in bot.py.
        """
        if ev.action_type == "raise" and ev.equity > 0.50:
            if ev.amount > 0:
                ev.amount = int(ev.amount * 1.20)
            ev.strategy_adjustment = 0.04
            reasons.append("maniac_value_sizing_up")
        if ev.action_type == "call":
            ev.fold_probability = 0.0
            reasons.append("maniac_call_down")

    def _classify(self, signals: dict) -> str:
        hands = signals.get("hands", 0)
        if hands < self.cfg.style_min_hands:
            return "unknown"

        vpip = signals.get("vpip", 0.30)
        pfr = signals.get("pfr", 0.20)

        if vpip > self.cfg.maniac_vpip_threshold and pfr > self.cfg.maniac_pfr_threshold:
            return "maniac"
        if vpip < self.cfg.nit_vpip_threshold and pfr < self.cfg.nit_pfr_threshold:
            return "nit"
        if pfr >= self.cfg.aggressive_pfr_threshold:
            return "aggressive"
        if vpip >= self.cfg.station_vpip_threshold and pfr <= self.cfg.station_pfr_threshold:
            return "station"
        return "regular"
