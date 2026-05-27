"""DecisionTracer: optional diagnostic logging for decision traceability.

5.0 principle: every large action should be explainable in terms of:
  - What range do we think the opponent has?
  - Where does the ChipEV come from?
  - Why does the situation allow this risk?
  - If blocked, which risk factor exceeded budget?

This module provides structured trace output for debugging and
evaluation without affecting the decision pipeline.
"""

import json
from typing import Dict, List, Optional


class DecisionTracer:
    """Records structured decision traces for diagnostics.

    Traces can be:
    - Printed to stdout (for local debugging)
    - Written to a file
    - Aggregated for post-match analysis

    The tracer is a no-op by default. Enable with trace_output_path.
    """

    def __init__(self, enabled: bool = False):
        self.enabled = enabled
        self.traces: List[dict] = []
        self.hand_count = 0

    def record(self, ctx, situation, opponent_signals: dict,
               hero_features, opponent_range,
               evaluations, selected):
        """Record a complete decision trace."""
        if not self.enabled:
            return

        self.hand_count += 1
        trace = {
            "hand_id": ctx.state.get("hand_id", "unknown"),
            "street": ctx.street,
            "hero_cards": ctx.cards,
            "board": ctx.board,
            "position": ctx.position,
            "scenario": ctx.scenario,
            "pot": ctx.pot,
            "stack": ctx.stack,
            "stack_bb": ctx.stack_bb,
            "spr": ctx.spr,
            "active_opponents": ctx.active_opponents,

            "situation": {
                "risk_mode": situation.risk_mode.value,
                "effective_stack_bb": situation.effective_stack_bb,
                "elimination_pressure": situation.elimination_pressure,
                "hero_chip_position": situation.hero_chip_position,
            },

            "opponent": {
                "style": self._classify_opponent(opponent_signals),
                "hands": opponent_signals.get("hands", 0),
                "vpip": opponent_signals.get("vpip", 0),
                "pfr": opponent_signals.get("pfr", 0),
                "threebet": opponent_signals.get("threebet", 0),
            },

            "hero_hand": {
                "rank": hero_features.made_hand_rank,
                "name": hero_features.made_hand_name,
                "draw_type": hero_features.draw_type,
                "showdown_hint": hero_features.showdown_strength_hint,
            },

            "range_info": {
                "combo_count": len(opponent_range) if opponent_range else 0,
            } if opponent_range else {},

            "candidates": [],
            "selected": {
                "action": selected.action_type,
                "amount": selected.amount,
                "equity": selected.equity,
                "chip_ev": selected.chip_ev,
                "risk_adjusted_ev": selected.risk_adjusted_ev,
                "reasons": selected.reasons,
            },
        }

        for ev in evaluations:
            trace["candidates"].append({
                "action": ev.action_type,
                "amount": ev.amount,
                "equity": round(ev.equity, 4),
                "chip_ev": round(ev.chip_ev, 2),
                "risk_adj_ev": round(ev.risk_adjusted_ev, 2),
                "fold_pct": round(ev.fold_probability, 3),
                "variance_pen": round(ev.variance_penalty, 2),
                "bust_pen": round(ev.bust_penalty, 2),
                "uncertainty_pen": round(ev.uncertainty_penalty, 2),
                "blocked": ev.blocked,
                "reasons": ev.reasons,
            })

        self.traces.append(trace)

    def _classify_opponent(self, signals: dict) -> str:
        hands = signals.get("hands", 0)
        if hands < 6:
            return "unknown"
        vpip = signals.get("vpip", 0.30)
        pfr = signals.get("pfr", 0.20)
        if vpip > 0.52 and pfr > 0.40:
            return "maniac"
        if vpip < 0.18 and pfr < 0.10:
            return "nit"
        if pfr >= 0.42:
            return "aggressive"
        if vpip >= 0.48 and pfr <= 0.20:
            return "station"
        return "regular"

    def flush(self, path: str = ""):
        """Write all traces to a file."""
        if not self.traces:
            return
        output_path = path or "trace_5_0.json"
        with open(output_path, "w") as f:
            json.dump(self.traces, f, indent=2, default=str)
        self.traces = []

    def summary(self) -> dict:
        """Return summary stats for all traced decisions."""
        if not self.traces:
            return {}
        actions = {}
        for t in self.traces:
            a = t.get("selected", {}).get("action", "unknown")
            actions[a] = actions.get(a, 0) + 1
        return {
            "total_decisions": len(self.traces),
            "action_distribution": actions,
        }
