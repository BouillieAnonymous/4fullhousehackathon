"""MyBot 5.3.4: 5.3.3 + ablation override support for parameter sensitivity experiments.

Ablation overrides (via env vars):
  ABLATION_STRATEGY_ADJUSTMENT_SCALE  — global scale on strategy_adjustment (E1)
  ABLATION_BALANCED_RISK_FACTOR       — overrides balanced_risk_factor (E2)
  ABLATION_VARIANCE_PENALTY_FACTOR    — overrides variance_penalty_factor (E3)
  ABLATION_BARREL_EXPLOIT_SCALE       — global scale on barrel exploit params (E4)
  ABLATION_COLD_START_CAUTION         — overrides cold_start_caution value (E5)
  ABLATION_ENABLE_COLD_START_CAUTION  — overrides enable_cold_start_caution (E5)
  ABLATION_POSITIONAL_CALL_BONUS      — overrides positional call_bonus (E6)

Parent: mybot_5_3_3 (per-position VPIP/PFR tracking + positional counter-strategy)
  - Positional counter-strategy: defend wider vs LP steals

Fixes over 5.3.1:
  - Skip exploitative adjustments vs balanced/regular opponents
  - Barrel exploit gated on VPIP > 0.30 (don't bluff tight players)
  - Risk penalties halved vs balanced opponents

Fix over 5.3.0:
  - strategy_adjustment wired into risk_adjusted_ev (was dead code)

New over 5.2.8:
  - Postflop opponent profile: 11 stats (texture-aware cbet folds, donk, etc.)
  - Re-raise freq-aware range narrowing (Pav v7.7 Phase 2a)
  - River MDF/V2B decision layer (Pav v7.9 decide_river)
  - Cold-start caution vs unknown opponents
  - Match standing perception (tanh modifier)
  - Barrel-folder exploit adjustments
  - Enabled uncertainty penalty + river bluff intercept
"""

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

# Track hand transitions for range reset
_LAST_HAND_ID = None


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
    global _LAST_HAND_ID

    try:
        # Warmup: do nothing
        if game_state.get("type") == "warmup":
            return {"action": "check"}

        # Phase 1: Parse state and compute situation
        ctx = DecisionContext.from_state(game_state, CFG)
        OPPONENT_MODEL.refresh(ctx)

        # P1-6 Fix: extract opponent stacks and pass to situation model
        opponent_stacks = _extract_opponent_stacks(ctx)
        situation = SITUATION_MODEL.evaluate(ctx, opponent_stacks)

        # P0-2 Fix: reset ranges when a new hand starts
        hand_id = game_state.get("hand_id", "")
        if hand_id != _LAST_HAND_ID:
            # Resolve fold outcomes from the previous hand before resetting
            if _LAST_HAND_ID:
                TRACER.on_new_hand(ctx)
            RANGE_UPDATER.reset_all()
            _LAST_HAND_ID = hand_id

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

            # 5.3.0: pass re_raise_freq for freq-aware range narrowing
            re_raise_freq = opponent_signals.get("re_raise_freq", 0.15)
            RANGE_UPDATER.apply_action_log(oid, ctx, profile_confidence,
                                            re_raise_freq=re_raise_freq)

            opponent_range = existing.weighted_combos if existing.weighted_combos else base_range
            range_confidence = existing.confidence if existing else "low"

        # Phase 4: Hand analysis and equity
        hero_features = HAND_ANALYZER.analyze(ctx.cards, ctx.board)
        equity = EQUITY_MODEL.estimate(ctx, opponent_range)

        # Phase 5: Generate candidates and compute ChipEV
        candidates = CANDIDATE_GENERATOR.generate(ctx, situation, opponent_signals)
        # P2-10 Fix: pass hero_features for blocker-aware fold equity
        evaluations = EV_ENGINE.evaluate(ctx, candidates, equity, opponent_range,
                                          opponent_signals, hero_features)

        # Capture diagnostic snapshots for top raise/all_in candidates
        for ev in evaluations[:3]:
            TRACER.record_decision_snapshot(ctx, ev, opponent_signals, hero_features)

        # Phase 6: Strategy adaptation (5.3.0: includes standing, barrel exploit)
        evaluations = STRATEGY_ADAPTER.adapt(evaluations, opponent_signals, ctx, situation)

        # 5.3.0: River MDF/V2B post-adjustment (runs on all evaluations)
        if CFG.enable_river_mdf or CFG.enable_river_v2b:
            for ev in evaluations:
                STRATEGY_ADAPTER._river_mdf_v2b_adjust(ev, opponent_signals, ctx)

        # 5.3.0: Cold-start caution + aggression call adjust
        if CFG.enable_cold_start_caution:
            any_unknown = OPPONENT_MODEL.any_cold_start_opponent(ctx)
            if any_unknown:
                for ev in evaluations:
                    STRATEGY_ADAPTER._cold_start_caution(ev, opponent_signals, ctx)
        for ev in evaluations:
            STRATEGY_ADAPTER._aggression_call_adjust(ev, opponent_signals)

        # P1 fix: normalize raises that hit the all-in ceiling after sizing changes
        maximum = ctx.stack + ctx.bet_this_street
        for ev in evaluations:
            if ev.action_type == "raise" and ev.amount >= maximum:
                ev.action_type = "all_in"

        # Recompute fold_prob and chip_ev for all evaluations after adapter
        # and normalization, using the EV engine's consistent model
        for ev in evaluations:
            EV_ENGINE.recompute_ev(ctx, ev, equity, opponent_signals, hero_features)

        # Re-apply adapter's strategy markers on top of recomputed base values
        for ev in evaluations:
            fm = getattr(ev, '_fold_mult', 1.0)
            if fm != 1.0:
                ev.fold_probability = min(0.65, ev.fold_probability * fm)
                # P2 fix: recompute chip_ev with modified fold probability
                # (don't call recompute_ev — it would overwrite fold_prob)
                if ev.action_type in ("raise", "all_in"):
                    maximum = ctx.stack + ctx.bet_this_street
                    raise_to = min(ev.amount, maximum) if ev.amount > 0 else maximum
                    hero_cost = max(0, raise_to - ctx.bet_this_street)
                    villain_add = max(0, raise_to - ctx.current_bet)
                    call_prob = 1.0 - ev.fold_probability
                    ev.chip_ev = ev.fold_probability * ctx.pot + call_prob * (
                        ev.equity * (ctx.pot + villain_add) - (1.0 - ev.equity) * hero_cost
                    )
            cm = getattr(ev, '_chip_mult', 1.0)
            if cm != 1.0:
                ev.chip_ev *= cm

        # Phase 7: Risk assessment and action selection
        # Pass hero_features for blocker-aware risk audit
        evaluations = RISK_ASSESSOR.assess(evaluations, situation, opponent_signals,
                                            range_confidence, profile_confidence, ctx,
                                            hero_features)
        selected = ACTION_SELECTOR.select(evaluations, ctx)

        # Trace the decision (diagnostics)
        TRACER.record(ctx, situation, opponent_signals, hero_features,
                       opponent_range, evaluations, selected)

        # Build legal action from selection
        action = LegalActionBuilder.build(selected, ctx)

        # Attach diagnostics for data collection (preserved by match.py)
        if selected.action_type in ("raise", "all_in"):
            blockers = getattr(hero_features, 'blocker_features', []) if hero_features else []
            action["_fp_features"] = {
                "street": ctx.street,
                "amount": selected.amount,
                "pot": ctx.pot,
                "owed": ctx.owed,
                "stack": ctx.stack,
                "active_opponents": ctx.active_opponents,
                "scenario": ctx.scenario,
                "wetness": ctx.board_texture.get("wetness", 0),
                "monotone": ctx.board_texture.get("monotone", False),
                "connected": ctx.board_texture.get("connected", False),
                "blockers": list(blockers),
                "opponent_vpip": opponent_signals.get("vpip", 0.30),
                "opponent_pfr": opponent_signals.get("pfr", 0.20),
                "opponent_hands": opponent_signals.get("hands", 0),
                "opponent_fold_to_3bet": opponent_signals.get("fold_to_3bet", 0.60),
                "is_limp_pot": getattr(ctx, 'last_aggressor_seat', None) is None,
                "is_facing_bet": ctx.owed > 0,
            }
            action["_fp_predicted"] = selected.fold_probability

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


def _extract_opponent_stacks(ctx) -> list:
    """Extract opponent stack sizes from the decision context."""
    stacks = []
    for p in ctx.players:
        seat = int(p.get("seat", -1))
        if seat == ctx.hero_seat:
            continue
        if p.get("is_folded", False):
            continue
        stack = int(p.get("stack", 0) or 0)
        if stack > 0:
            stacks.append(stack)
    return stacks
