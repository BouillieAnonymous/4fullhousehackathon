"""StrategyAdapter: limited exploitative adjustments after EV computation.

5.0 principle: strategy adaptation sits BETWEEN EV and Risk layers.
It allows fine-tuning of frequencies and sizing based on reliable
opponent profiles, but CANNOT:
- Skip EV and create new aggressive actions
- Change all-in decisions based on low-confidence profiles
- Treat default constants as evidence of opponent behavior

This is NOT a replacement for EV-based decision making. It's a
calibration layer for sizing and frequency when profiles are reliable.
"""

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
              ctx) -> List[ActionEvaluation]:
        """Apply strategy adjustments to all evaluations.

        Returns the (possibly modified) list of evaluations.
        Modifications are documented in each evaluation's reasons list.
        """
        hands = signals.get("hands", 0)
        if hands < self.cfg.style_min_hands:
            return evaluations

        if not self.cfg.enable_freq_mods:
            return evaluations

        style = self._classify(signals)
        if style == "unknown":
            return evaluations

        for ev in evaluations:
            self._adjust_single(ev, style, signals, ctx)

        return evaluations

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

    def _vs_station(self, ev, amount, reasons, ctx):
        """Vs calling station: value bet bigger, bluff less."""
        if ev.action_type == "raise" and amount > 0:
            if ev.equity > 0.55:  # Value-oriented
                new_amount = int(amount * self.cfg.k_value_size_vs_station)
                ev.amount = new_amount
                # P2 fix: recompute fold probability matching EV engine model
                pot_pct = new_amount / max(1, ctx.pot)
                if ctx.owed > 0:
                    multiplier = min(3.0, new_amount / max(1, ctx.current_bet))
                    new_fold = 0.25 + 0.05 * multiplier
                else:
                    if pot_pct < 0.4:
                        new_fold = 0.20
                    elif pot_pct < 0.7:
                        new_fold = 0.30
                    else:
                        new_fold = 0.38
                ev.fold_probability = min(0.65, new_fold)
                # P1 fix: recompute EV with the new sizing
                maximum = ctx.stack + ctx.bet_this_street
                raise_to = min(new_amount, maximum)
                hero_cost = max(0, raise_to - ctx.bet_this_street)
                villain_add = max(0, raise_to - ctx.current_bet)
                call_prob = 1.0 - ev.fold_probability
                ev.chip_ev = ev.fold_probability * ctx.pot + call_prob * (
                    ev.equity * (ctx.pot + villain_add) - (1.0 - ev.equity) * hero_cost
                )
                ev.strategy_adjustment = 0.05
                reasons.append("station_value_sizing_up")
            elif ev.equity < 0.35:  # Bluff
                ev.chip_ev *= 0.60
                ev.strategy_adjustment = -0.05
                reasons.append("station_reduce_bluff")

    def _vs_nit(self, ev, signals, reasons, ctx):
        """Vs nit: bluff more, steal more with small bets."""
        if ev.action_type == "raise" and ev.equity < 0.35:
            # Bluff more vs nit
            ev.fold_probability = min(0.65, ev.fold_probability * self.cfg.k_bluff_freq_vs_nit)
            # Recompute chip_ev with increased fold equity
            call_prob = 1.0 - ev.fold_probability
            maximum = ctx.stack + ctx.bet_this_street
            raise_to = min(ev.amount, maximum) if ev.amount > 0 else maximum
            hero_cost = max(0, raise_to - ctx.bet_this_street)
            villain_add = max(0, raise_to - ctx.current_bet)
            ev.chip_ev = ev.fold_probability * ctx.pot + call_prob * (
                ev.equity * (ctx.pot + villain_add) - (1.0 - ev.equity) * hero_cost
            )
            ev.strategy_adjustment = 0.03
            reasons.append("nit_bluff_freq_up")

    def _vs_aggressive(self, ev, reasons, ctx):
        """Vs aggressive: reduce bluffing, tighten calling."""
        if ev.action_type in ("raise", "all_in") and ev.equity < 0.40:
            # Downgrade marginal aggression
            ev.chip_ev *= self.cfg.k_fold_to_aggression
            ev.strategy_adjustment = -0.04
            reasons.append("aggressive_reduce_bluff")

    def _vs_maniac(self, ev, reasons, ctx):
        """Vs maniac: value bet bigger, call down lighter."""
        if ev.action_type == "raise" and ev.equity > 0.50:
            if ev.amount > 0:
                old_amount = ev.amount
                new_amount = int(old_amount * 1.20)
                ev.amount = new_amount
                # P2 fix: recompute fold probability matching EV engine model
                pot_pct = new_amount / max(1, ctx.pot)
                if ctx.owed > 0:
                    multiplier = min(3.0, new_amount / max(1, ctx.current_bet))
                    new_fold = 0.25 + 0.05 * multiplier
                else:
                    if pot_pct < 0.4:
                        new_fold = 0.20
                    elif pot_pct < 0.7:
                        new_fold = 0.30
                    else:
                        new_fold = 0.38
                ev.fold_probability = min(0.65, new_fold)
                # P1 fix: recompute EV with new sizing
                maximum = ctx.stack + ctx.bet_this_street
                raise_to = min(new_amount, maximum)
                hero_cost = max(0, raise_to - ctx.bet_this_street)
                villain_add = max(0, raise_to - ctx.current_bet)
                call_prob = 1.0 - ev.fold_probability
                ev.chip_ev = ev.fold_probability * ctx.pot + call_prob * (
                    ev.equity * (ctx.pot + villain_add) - (1.0 - ev.equity) * hero_cost
                )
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
