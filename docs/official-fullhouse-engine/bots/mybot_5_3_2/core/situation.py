"""MatchSituationModel: situational awareness and risk budgeting.

5.0 principle: ChipEV > 0 does NOT mean the same thing in every situation.
This module computes the match context that informs risk-adjusted decisions.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

from config import Config

BIG_BLIND = 100
STARTING_STACK = 10000


class RiskMode(Enum):
    NORMAL = "normal"
    SHORT_STACK = "short_stack"
    PROTECT_LEAD = "protect_lead"
    CRITICAL_SURVIVAL = "critical_survival"
    RECOVERY = "recovery"


@dataclass
class MatchSituation:
    """Current match situation — feeds into risk assessment.

    This is the output of MatchSituationModel. It describes the tournament
    context for the current decision, not the hand itself.
    """
    stack_bb: float = 100.0
    effective_stack_bb: float = 100.0
    pot_bb: float = 0.0
    spr: float = 999.0
    active_opponents: int = 1
    players_remaining: int = 2

    # Chip position
    hero_chip_position: str = "middle"  # leader / middle / trailing
    leader_gap_bb: float = 0.0
    deficit_to_average_bb: float = 0.0
    drawdown_from_peak_bb: float = 0.0

    # 5.3.0: Cumulative match chip delta (positive = winning)
    match_delta_bb: float = 0.0

    # Game stage
    hands_remaining_or_stage: str = "unknown"

    # Risk
    elimination_pressure: float = 0.0
    risk_mode: RiskMode = RiskMode.NORMAL


@dataclass
class SelfRiskHistory:
    """Tracks hero's own risk exposure across the match.

    5.0 principle: history describes risk exposure and chip trajectory,
    NOT emotions. No "tilt" or "momentum" — only measurable state.
    """
    initial_stack: int = STARTING_STACK
    current_stack: int = STARTING_STACK
    peak_stack: int = STARTING_STACK
    lowest_stack: int = STARTING_STACK
    drawdown_from_peak: int = 0
    high_risk_action_count: int = 0
    all_in_exposure_count: int = 0
    large_pot_exposure_count: int = 0
    risk_budget_consumed: float = 0.0

    def update(self, current_stack: int):
        self.current_stack = current_stack
        if current_stack > self.peak_stack:
            self.peak_stack = current_stack
        if current_stack < self.lowest_stack:
            self.lowest_stack = current_stack
        self.drawdown_from_peak = self.peak_stack - current_stack


class MatchSituationModel:
    """Computes MatchSituation and risk_mode from DecisionContext.

    Input: DecisionContext (+ optional SelfRiskHistory)
    Output: MatchSituation
    """

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.history = SelfRiskHistory()

    def evaluate(self, ctx, opponent_stacks: Optional[List[int]] = None) -> MatchSituation:
        stack_bb = ctx.stack_bb
        effective_stack_bb = ctx.effective_stack / float(BIG_BLIND)
        pot_bb = ctx.pot / float(BIG_BLIND)
        spr = ctx.spr

        players_remaining = len([p for p in ctx.players
                                 if not p.get("is_folded", False) and int(p.get("stack", 0) or 0) > 0])

        # Chip position analysis
        all_stacks = opponent_stacks or []
        hero_chip_position = "middle"
        leader_gap_bb = 0.0
        deficit_to_average_bb = 0.0

        if all_stacks:
            all_with_hero = all_stacks + [ctx.stack]
            max_stack = max(all_with_hero)
            avg_stack = sum(all_with_hero) / len(all_with_hero)

            if ctx.stack >= max_stack:
                hero_chip_position = "leader"
            elif ctx.stack < avg_stack * 0.5:
                hero_chip_position = "trailing"
            else:
                hero_chip_position = "middle"

            leader_gap_bb = (max_stack - ctx.stack) / float(BIG_BLIND)
            deficit_to_average_bb = (avg_stack - ctx.stack) / float(BIG_BLIND)

        # Drawdown tracking
        self.history.update(ctx.stack)
        drawdown_from_peak_bb = self.history.drawdown_from_peak / float(BIG_BLIND)

        # Elimination pressure: how close to busting?
        elimination_pressure = 1.0 - (stack_bb / max(1.0, stack_bb + 20.0))
        if stack_bb < 15:
            elimination_pressure = min(1.0, elimination_pressure + 0.3)
        elif stack_bb < 25:
            elimination_pressure = min(1.0, elimination_pressure + 0.15)

        # Risk mode classification
        risk_mode = self._classify_risk_mode(stack_bb, effective_stack_bb, hero_chip_position,
                                              drawdown_from_peak_bb, elimination_pressure)

        # 5.3.0: Match standing — cumulative chip delta in BB
        invested = sum(e.get("amount", 0) for e in ctx.action_log
                       if e.get("seat") == ctx.hero_seat)
        match_delta_chips = ctx.stack + invested - STARTING_STACK
        match_delta_bb = match_delta_chips / float(BIG_BLIND)

        return MatchSituation(
            stack_bb=stack_bb,
            effective_stack_bb=effective_stack_bb,
            pot_bb=pot_bb,
            spr=spr,
            active_opponents=ctx.active_opponents,
            players_remaining=players_remaining,
            hero_chip_position=hero_chip_position,
            leader_gap_bb=leader_gap_bb,
            deficit_to_average_bb=deficit_to_average_bb,
            drawdown_from_peak_bb=drawdown_from_peak_bb,
            match_delta_bb=match_delta_bb,
            hands_remaining_or_stage="unknown",
            elimination_pressure=elimination_pressure,
            risk_mode=risk_mode,
        )

    def _classify_risk_mode(self, stack_bb, eff_stack_bb, chip_pos, drawdown_bb, elim_pressure):
        # Short stack: effective stack < 20bb → specialized shove/fold
        if eff_stack_bb < 15:
            return RiskMode.SHORT_STACK

        # Critical survival: near elimination
        if stack_bb < 12 or elim_pressure > 0.7:
            return RiskMode.CRITICAL_SURVIVAL

        # Protect lead: big stack, don't blow it
        if stack_bb > self.cfg.protect_lead_threshold_bb and chip_pos == "leader":
            return RiskMode.PROTECT_LEAD

        # Recovery: behind but still has room to operate
        if stack_bb < self.cfg.recovery_deficit_threshold_bb and chip_pos == "trailing":
            return RiskMode.RECOVERY

        return RiskMode.NORMAL

    def record_action_risk(self, risk_fraction: float, action_type: str):
        """Update self-risk history after taking an action."""
        if risk_fraction > 0.3:
            self.history.high_risk_action_count += 1
        if action_type == "all_in":
            self.history.all_in_exposure_count += 1
        if risk_fraction > 0.2:
            self.history.large_pot_exposure_count += 1
        self.history.risk_budget_consumed += risk_fraction
