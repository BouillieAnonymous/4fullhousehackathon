"""ExploitGate: confidence-gated exploitation with only 2 opponent stats.

5.4.0: Replaces StrategyAdapter (5-class style system, 4 adjustment types,
barrel exploit, cold-start, river MDF/V2B, positional counter-strategy,
match standing). New design:

  Default: GTO — no adjustments.
  If opponent confidence >= 0.5 (10+ hands) AND clear deviation detected:
    → Apply SMALL (+-2-3% pot) adjustment to chip_ev via strategy_adjustment.
  All adjustments × confidence (gradual activation).
  No style classification, no barrel exploits, no positional tracking.
"""

from typing import List

from config import Config
from core.actions import ActionEvaluation


class StrategyAdapter:
    """Now ExploitGate: minimal, confidence-gated exploitation.

    Kept the class name "StrategyAdapter" for backwards compatibility
    with bot.py imports. Internally completely rewritten.
    """

    def __init__(self, cfg: Config):
        self.cfg = cfg

    def adapt(self, evaluations: List[ActionEvaluation], signals: dict,
              ctx, situation=None) -> List[ActionEvaluation]:
        """Apply confidence-gated exploitation adjustments.

        Only activates when:
        1. Confidence >= 0.5 (10+ hands observed)
        2. Opponent shows clear deviation from population baseline

        All adjustments are +-2-3% pot, scaled by confidence.
        """
        hands = signals.get("hands", 0)
        confidence = signals.get("confidence", 0.0)

        # Below 10 hands: no exploitation. Pure GTO baseline.
        if confidence < 0.5:
            return evaluations

        is_loose = signals.get("is_loose", False)
        is_tight = signals.get("is_tight", False)
        is_aggressive_opener = signals.get("is_aggressive_opener", False)
        is_passive_opener = signals.get("is_passive_opener", False)

        for ev in evaluations:
            # ── Exploit loose opponents (calling stations) ──
            if is_loose:
                if ev.action_type in ("raise", "all_in") and ev.equity > 0.50:
                    # Value bet bigger: they call too wide
                    ev.strategy_adjustment += 0.02 * confidence
                elif ev.action_type in ("raise", "all_in") and ev.equity < 0.35:
                    # Bluff less: they don't fold
                    ev.strategy_adjustment -= 0.03 * confidence

            # ── Exploit tight opponents (over-folders) ──
            if is_tight:
                if ev.action_type in ("raise", "all_in") and ev.equity < 0.40:
                    # Bluff more: they fold too much
                    ev.strategy_adjustment += 0.03 * confidence

            # ── Exploit aggressive openers (wide preflop range) ──
            if is_aggressive_opener:
                if ev.action_type == "call":
                    # Defend wider: their range is weak
                    ev.strategy_adjustment += 0.02 * confidence

            # ── Exploit passive openers (only raise strong) ──
            if is_passive_opener:
                if ev.action_type == "call":
                    # Tighten calling: their raises mean strength
                    ev.strategy_adjustment -= 0.02 * confidence

        return evaluations

    # ── Stub methods for backwards compatibility with bot.py ──

    def _river_mdf_v2b_adjust(self, ev, signals, ctx):
        pass  # 5.4.0: removed

    def _cold_start_caution(self, ev, signals, ctx):
        pass  # 5.4.0: removed

    def _aggression_call_adjust(self, ev, signals):
        pass  # 5.4.0: removed
