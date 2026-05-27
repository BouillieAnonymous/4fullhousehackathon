"""MyBot 5.0: Range-driven, risk-adjusted decision engine.

Architecture:
  DecisionContext → MatchSituation → OpponentModel → TargetOpponent
  → Range (Preflop + CurrentHand) → HeroHand → Equity
  → Candidates → ActionEV → StrategyAdapter → RiskAssessor → Selector
  → LegalAction

5.0 rebuild principles:
  1. Opponent range is the cognitive core, not style labels
  2. ChipEV is the base, RiskAdjustedEV is the selection criterion
  3. Current-hand street-by-street actions drive range narrowing
  4. Risk layer can reduce/block but never bypass EV evaluation
  5. No postflop stats from engine (they're not reliable)
"""

import traceback

from config import Config

from core.context import DecisionContext
from core.situation import MatchSituationModel
from core.actions import CandidateActionGenerator, LegalActionBuilder

from models.opponent import OpponentModel
from models.target_opponent import TargetOpponentResolver
from models.range_preflop import RangePreflopModel
from models.range_current_hand import CurrentHandRangeUpdater
from models.hero_hand import HeroHandAnalyzer
from models.equity import EquityModel

from decision.ev_engine import ActionEVEngine
from decision.strategy_adapter import StrategyAdapter
from decision.risk_assessor import RiskAssessor
from decision.selector import ActionSelector

from diagnostics.trace import DecisionTracer


# ---------------------------------------------------------------------------
# Singleton instances (module-level, initialized once at load time)
# ---------------------------------------------------------------------------

CFG = Config()

# Core
SITUATION_MODEL = MatchSituationModel(CFG)
CANDIDATE_GENERATOR = CandidateActionGenerator(CFG)

# Models
OPPONENT_MODEL = OpponentModel(CFG)
TARGET_RESOLVER = TargetOpponentResolver()
RANGE_PREFLOP = RangePreflopModel()
RANGE_UPDATER = CurrentHandRangeUpdater()
HAND_ANALYZER = HeroHandAnalyzer()
EQUITY_MODEL = EquityModel(CFG)

# Decision
EV_ENGINE = ActionEVEngine(EQUITY_MODEL)
STRATEGY_ADAPTER = StrategyAdapter(CFG)
RISK_ASSESSOR = RiskAssessor(CFG)
ACTION_SELECTOR = ActionSelector(CFG)

# Diagnostics
TRACER = DecisionTracer()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def decide(game_state: dict) -> dict:
    """Engine entry point. Called once per decision point.

    Follows the 5.0 pipeline:
      parse → situation → profiles → target/range → equity
      → candidates → chip EV → strategy adjustment
      → risk assessment → selection → legal action
    """
    try:
        # Warmup: do nothing
        if game_state.get("type") == "warmup":
            return {"action": "check"}

        # Phase 1: Parse state and compute situation
        ctx = DecisionContext.from_state(game_state, CFG)
        OPPONENT_MODEL.refresh(ctx)
        situation = SITUATION_MODEL.evaluate(ctx)

        # Phase 2: Identify target opponent and build profiles
        target = TARGET_RESOLVER.primary(ctx)
        opponent_id = target.bot_id if target else ctx.last_aggressor_id
        opponent_signals = OPPONENT_MODEL.signals(opponent_id)
        profile_confidence = OPPONENT_MODEL.confidence(opponent_id)

        # Phase 3: Build opponent range
        # 3a: Preflop base range
        base_range = RANGE_PREFLOP.estimate_opponent_range(ctx, opponent_signals)

        # 3b: Current-hand range updates (street-by-street action narrowing)
        opponent_range = None
        range_confidence = "low"
        if target and base_range:
            oid = target.bot_id
            existing = RANGE_UPDATER.get_range(oid)
            if existing is None:
                existing = RANGE_UPDATER.init_range(oid, base_range)
            opponent_range = existing.weighted_combos if existing else base_range
            range_confidence = existing.confidence if existing else "low"

        # Phase 4: Hand analysis and equity
        hero_features = HAND_ANALYZER.analyze(ctx.cards, ctx.board)
        equity = EQUITY_MODEL.estimate(ctx, opponent_range)

        # Phase 5: Generate candidates and compute ChipEV
        candidates = CANDIDATE_GENERATOR.generate(ctx)
        evaluations = EV_ENGINE.evaluate(ctx, candidates, equity, opponent_range, opponent_signals)

        # Phase 6: Strategy adaptation (limited, confidence-gated)
        evaluations = STRATEGY_ADAPTER.adapt(evaluations, opponent_signals, ctx)

        # Phase 7: Risk assessment and action selection
        evaluations = RISK_ASSESSOR.assess(evaluations, situation, opponent_signals,
                                            range_confidence, ctx)
        selected = ACTION_SELECTOR.select(evaluations, ctx)

        # Trace the decision (diagnostics)
        TRACER.record(ctx, situation, opponent_signals, hero_features,
                       opponent_range, evaluations, selected)

        # Build legal action from selection
        action = LegalActionBuilder.build(selected, ctx)

        # Update risk history
        risk_frac = ctx.action_risk_fraction(action)
        SITUATION_MODEL.record_action_risk(risk_frac, action.get("action", "fold"))

        return action

    except Exception:
        # Fail-safe: return the most conservative legal action
        if game_state.get("can_check", False):
            return {"action": "check"}
        owed = int(game_state.get("amount_owed", 0) or 0)
        if owed <= int(game_state.get("pot", 0) or 0) * 0.08:
            return {"action": "call"}
        return {"action": "fold"}
