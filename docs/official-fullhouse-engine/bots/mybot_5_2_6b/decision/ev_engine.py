"""ActionEVEngine: computes ChipEV for each candidate action.

5.0 principle: ChipEV is the foundation — every action is first evaluated
for its expected chip return. Risk adjustment happens AFTER EV computation,
not instead of it.

EV formulas (all relative to current decision point):
  EV(fold) = 0
  EV(check) = equity * pot  (simplified showdown model)
  EV(call) = equity * pot - (1 - equity) * call_cost
  EV(bet) = fold_pct * pot + (1 - fold_pct) * EV_when_called
"""

import math
import os
from typing import List, Optional

from core.actions import ActionEvaluation, CandidateAction
from models.equity import EquityModel


# ---------------------------------------------------------------------------
# ML model loading (optional — falls back to heuristic if no weights)
# ---------------------------------------------------------------------------

DATA_DIR = os.environ.get("BOT_DATA_DIR",
                          os.path.join(os.path.dirname(__file__), "..", "data"))

_FOLD_MODEL = None  # Will be populated if fold_model.npz is found
_FOLD_MODEL_TYPE = None  # "lr" or "mlp"


def _try_load_fold_model():
    """Attempt to load ML fold-probability weights at import time."""
    global _FOLD_MODEL, _FOLD_MODEL_TYPE

    # Try combined LR model first
    lr_path = os.path.join(DATA_DIR, "fold_model.npz")
    if os.path.exists(lr_path):
        try:
            data = _np_load(lr_path)
            if "coef" in data and "intercept" in data:
                _FOLD_MODEL = {
                    "coef": data["coef"],
                    "intercept": data["intercept"],
                    "scaler_mean": data.get("scaler_mean"),
                    "scaler_scale": data.get("scaler_scale"),
                }
                _FOLD_MODEL_TYPE = "lr"
                return True
        except Exception:
            pass

    # Try MLP model
    mlp_path = os.path.join(DATA_DIR, "fold_model_mlp.npz")
    if os.path.exists(mlp_path):
        try:
            data = _np_load(mlp_path)
            n_layers = int(data.get("n_layers", 0))
            if n_layers > 0:
                layers = []
                for i in range(n_layers):
                    layers.append((data[f"w{i}"], data[f"b{i}"]))
                _FOLD_MODEL = {
                    "layers": layers,
                    "scaler_mean": data.get("scaler_mean"),
                    "scaler_scale": data.get("scaler_scale"),
                }
                _FOLD_MODEL_TYPE = "mlp"
                return True
        except Exception:
            pass

    return False


def _np_load(path):
    """Load a .npz file. Isolated so numpy import is optional."""
    import numpy as np
    return dict(np.load(path))


_ML_ENABLED = _try_load_fold_model()


def _extract_fold_features(ctx, action_type, amount, signals, hero_features):
    """Extract the 20-dim feature vector for ML fold probability.

    Must match the feature engineering in scripts/train_fold_model.py exactly.
    Returns None if numpy is not available.
    """
    try:
        import numpy as np
    except ImportError:
        return None

    blockers = getattr(hero_features, 'blocker_features', []) if hero_features else []
    pot = max(1, ctx.pot)

    feat = np.array([
        1.0 if ctx.street == "preflop" else 0.0,
        1.0 if ctx.street == "flop" else 0.0,
        1.0 if ctx.street == "turn" else 0.0,
        1.0 if ctx.street == "river" else 0.0,
        math.log(max(1, amount) / pot),
        1.0 if ctx.owed > 0 else 0.0,
        float(ctx.board_texture.get("wetness", 0)),
        1.0 if ctx.board_texture.get("monotone", False) else 0.0,
        1.0 if ctx.board_texture.get("connected", False) else 0.0,
        1.0 if "nut_flush_blocker" in blockers else 0.0,
        1.0 if "high_flush_blocker" in blockers else 0.0,
        1.0 if "straight_blocker" in blockers else 0.0,
        signals.get("vpip", 0.30),
        signals.get("pfr", 0.20),
        math.log(signals.get("hands", 0) + 1),
        signals.get("fold_to_3bet", 0.60),
        float(ctx.active_opponents),
        1.0 if getattr(ctx, 'last_aggressor_seat', None) is None else 0.0,
        1.0 if ctx.scenario == "face_open" else 0.0,
        1.0 if ctx.scenario in ("face_3bet", "face_4bet_plus") else 0.0,
    ], dtype=np.float64)
    return feat


def _predict_fold_ml(features, ctx=None, signals=None):
    """Run ML inference for fold probability. Returns float in [0.03, 0.65].

    After raw ML prediction, applies a light opponent-aware calibration to
    correct for the training data's over-representation of weak opponents
    (who fold 70%+). The calibration is deliberately lighter than the old
    heuristic — it only adjusts for the strongest signal (opponent type).
    """
    if _FOLD_MODEL is None or features is None:
        return None

    try:
        import numpy as np

        # Apply scaler if available
        if (_FOLD_MODEL.get("scaler_mean") is not None
                and _FOLD_MODEL.get("scaler_scale") is not None):
            features = (features - _FOLD_MODEL["scaler_mean"]) / _FOLD_MODEL["scaler_scale"]

        if _FOLD_MODEL_TYPE == "lr":
            logit = np.dot(_FOLD_MODEL["coef"], features) + _FOLD_MODEL["intercept"]
            prob = 1.0 / (1.0 + math.exp(-float(logit[0])))

        elif _FOLD_MODEL_TYPE == "mlp":
            x = features
            for w, b in _FOLD_MODEL["layers"]:
                x = np.dot(w, x) + b
                # ReLU activation
                x = np.maximum(0, x)
            # Output layer is the last layer without activation → sigmoid
            prob = 1.0 / (1.0 + math.exp(-float(x[0])))

        else:
            return None

        # ---- Opponent-aware calibration ----
        # Training data: 70% fold rate overall, but 3-7% vs aggro/maniac.
        # Without calibration, ML over-estimates fold equity vs strong opponents.
        if ctx is not None and signals is not None:
            prob = _calibrate_ml_prob(prob, ctx, signals)

        return max(0.03, min(0.65, prob))

    except Exception:
        return None


def _calibrate_ml_prob(prob, ctx, signals):
    """Apply light opponent/risk calibration to ML fold probability.

    The ML model (AUC=0.857) is more accurate than the heuristic (AUC=0.645)
    but was trained on data dominated by weak opponents. This calibration
    corrects for opponent type and high-risk situations with multiplicative
    factors — lighter than the old heuristic's ad-hoc adjustments.
    """
    pfr = signals.get("pfr", 0.20)
    hands = signals.get("hands", 0)

    # Opponent-type calibration (strongest signal from data analysis)
    if hands >= 6:
        if pfr > 0.40:
            prob *= 0.35   # Aggro/maniac: fold rate ~3-7% in training data
        elif pfr > 0.25:
            prob *= 0.65   # Tight-aggressive: less fold equity
        elif pfr < 0.10:
            prob *= 1.15   # Nit: folds 84% in training data — boost slightly

    elif hands >= 3:
        # Limited data: gentle calibration toward population mean
        if pfr > 0.35:
            prob *= 0.55
        elif pfr < 0.08:
            prob *= 1.08

    # Multiway: geometric discount per extra opponent
    if ctx.active_opponents > 1:
        prob *= 0.35 ** (ctx.active_opponents - 1)

    # Deep-stack river: opponents call wider, fold less
    stack_bb = getattr(ctx, 'stack_bb', 50)
    if ctx.street == "river" and stack_bb > 50:
        prob *= 0.75

    return prob


class ActionEVEngine:
    """Computes ChipEV for each candidate action.

    The model is deliberately conservative where data is missing:
    - fold_probability is only adjusted with reliable evidence
    - reraise risk is preserved in large bluff calculations
    - postflop fold equity is NOT inflated by missing data
    """

    def __init__(self, equity_model: EquityModel):
        self.equity_model = equity_model

    def evaluate(self, ctx, candidates: List[CandidateAction], equity: float,
                 villain_range, signals: dict, hero_features=None) -> List[ActionEvaluation]:
        """Compute ChipEV for all candidates. Returns ranked list."""
        results = []
        for cand in candidates:
            ev = self._compute_ev(ctx, cand, equity, villain_range, signals, hero_features)
            results.append(ev)
        results.sort(key=lambda x: x.risk_adjusted_ev if x.risk_adjusted_ev != 0 else x.chip_ev, reverse=True)
        return results

    def recompute_ev(self, ctx, ev: ActionEvaluation, equity: float,
                     signals: dict, hero_features=None):
        """Recompute fold_prob and chip_ev for an already-evaluated action.

        Used after strategy_adapter changes sizing (or when raise is
        normalized to all_in) to keep EV consistent with the final amount.
        """
        if ev.action_type in ("raise", "all_in"):
            ev.fold_probability = self._estimate_fold_probability(
                ctx, ev.action_type, ev.amount, signals, hero_features
            )
            if ev.action_type == "all_in":
                maximum = ctx.stack + ctx.bet_this_street
                ev.chip_ev = self._ev_bet_or_raise(ctx, maximum, equity, ev.fold_probability, signals)
            else:
                ev.chip_ev = self._ev_bet_or_raise(ctx, ev.amount, equity, ev.fold_probability, signals)
        elif ev.action_type == "call":
            cost = ctx.effective_owed
            ev.chip_ev = equity * ctx.pot - (1.0 - equity) * cost
            # 5.2.4: Wire dead call discipline params
            ev.chip_ev -= self._call_penalty(ctx, signals)

    def _compute_ev(self, ctx, cand: CandidateAction, equity: float,
                    villain_range, signals: dict, hero_features=None) -> ActionEvaluation:
        action_type = cand.action_type
        amount = cand.amount
        fold_prob = self._estimate_fold_probability(ctx, action_type, amount, signals, hero_features)

        if action_type == "fold":
            chip_ev = 0.0
        elif action_type == "check":
            chip_ev = equity * ctx.pot  # simplified: showdown value of free card
        elif action_type == "call":
            # P1-4 Fix: incremental EV at decision point.
            # pot already contains opponent's bet. We risk 'cost' to win 'pot'.
            # EV = equity * pot - (1-equity) * cost
            cost = ctx.effective_owed
            chip_ev = equity * ctx.pot - (1.0 - equity) * cost
            # 5.2.4: Wire dead call discipline params
            chip_ev -= self._call_penalty(ctx, signals)
        elif action_type == "raise":
            # P1 fix: if raise amount hits the ceiling, it becomes all_in.
            # Normalize now so EV/risk use all_in assumptions.
            maximum = ctx.stack + ctx.bet_this_street
            if amount >= maximum:
                action_type = "all_in"
                fold_prob = self._estimate_fold_probability(ctx, "all_in", maximum, signals, hero_features)
                chip_ev = self._ev_bet_or_raise(ctx, maximum, equity, fold_prob, signals)
            else:
                chip_ev = self._ev_bet_or_raise(ctx, amount, equity, fold_prob, signals)
                # 5.2.6b: penalize postflop raises below equity thresholds
                chip_ev -= self._postflop_raise_penalty(ctx, equity)
        elif action_type == "all_in":
            maximum = ctx.stack + ctx.bet_this_street
            chip_ev = self._ev_bet_or_raise(ctx, maximum, equity, fold_prob, signals)
            # 5.2.6b: penalize postflop all-ins below equity thresholds
            chip_ev -= self._postflop_raise_penalty(ctx, equity)
        else:
            chip_ev = 0.0

        return ActionEvaluation(
            action_type=action_type,
            amount=amount,
            equity=equity,
            fold_probability=fold_prob,
            chip_ev=chip_ev,
        )

    def _postflop_raise_penalty(self, ctx, equity: float) -> float:
        """5.2.6b: Gently penalize raises below equity thresholds.

        Does NOT block — just makes low-equity raises less likely to win
        the EV comparison against call/fold. Preflop is skipped (uses
        mixed-frequency pipeline instead).
        """
        if ctx.street == "preflop":
            return 0.0
        cfg = self.equity_model.cfg
        penalty = 0.0
        if equity < cfg.value_bet_equity:
            gap = cfg.value_bet_equity - equity
            penalty += gap * 0.15 * ctx.pot
        if equity < cfg.thin_value_equity:
            gap = cfg.thin_value_equity - equity
            penalty += gap * 0.10 * ctx.pot
        return penalty

    def _call_penalty(self, ctx, signals: dict) -> float:
        """5.2.5: Adaptive call discipline penalty.

        Scales call_buffer by opponent type:
        - Aggressive/nit (Pav-like): strict — full penalty
        - Station/loose (official pool): relaxed — call more, extract value
        - Regular/unknown: moderate

        multiway_call_tax and wet_board_call_tax are NOT scaled by opponent
        type — board texture and multiway dynamics are opponent-independent.
        """
        cfg = self.equity_model.cfg
        scale = self._call_penalty_scale(signals, cfg)
        penalty = cfg.call_buffer * ctx.pot * scale
        if ctx.active_opponents > 1:
            penalty += cfg.multiway_call_tax * (ctx.active_opponents - 1) * ctx.pot
        wetness = ctx.board_texture.get("wetness", 0)
        if wetness >= 2:
            penalty += cfg.wet_board_call_tax * ctx.pot
        return penalty

    def _call_penalty_scale(self, signals: dict, cfg) -> float:
        """Determine penalty scale from opponent VPIP/PFR profile.

        Uses the same classification logic as OpponentModel.classify().
        Lower scale = more calls allowed (station/loose opponents).
        Higher scale = fewer calls (aggressive/tight opponents).
        """
        hands = signals.get("hands", 0)
        vpip = signals.get("vpip", 0.30)
        pfr = signals.get("pfr", 0.20)

        if hands < cfg.style_min_hands:
            return cfg.call_penalty_scale_unknown

        if vpip > cfg.maniac_vpip_threshold and pfr > cfg.maniac_pfr_threshold:
            return cfg.call_penalty_scale_maniac
        if vpip < cfg.nit_vpip_threshold and pfr < cfg.nit_pfr_threshold:
            return cfg.call_penalty_scale_nit
        if pfr >= cfg.aggressive_pfr_threshold:
            return cfg.call_penalty_scale_aggressive
        if vpip >= cfg.station_vpip_threshold and pfr <= cfg.station_pfr_threshold:
            return cfg.call_penalty_scale_station
        return cfg.call_penalty_scale_regular

    def _ev_bet_or_raise(self, ctx, bet_amount: int, equity: float,
                          fold_prob: float, signals: dict) -> float:
        """EV of a bet or raise action (incremental at decision point).

        bet_amount is the raise-TO total (as generated by CandidateAction).
        hero_cost = bet_amount - ctx.bet_this_street (additional chips hero risks).
        villain_call = max(0, bet_amount - ctx.current_bet) (chips villain adds to pot).

        EV = fold_pct * pot + call_pct * EV_when_called
        EV_when_called = equity * (pot + villain_call) - (1-equity) * hero_cost
        """
        maximum = ctx.stack + ctx.bet_this_street  # P1 fix: legal raise-to ceiling
        raise_to = min(bet_amount, maximum)
        hero_cost = max(0, raise_to - ctx.bet_this_street)
        villain_add = max(0, raise_to - ctx.current_bet)
        call_prob = 1.0 - fold_prob

        ev_when_called = equity * (ctx.pot + villain_add) - (1.0 - equity) * hero_cost

        # Risk of being reraised (conservative: reduce EV for large bets)
        reraise_penalty = 0.0
        if ctx.street in ("flop", "turn") and hero_cost > ctx.pot * 0.5:
            reraise_penalty = 0.05 * hero_cost

        return fold_prob * ctx.pot + call_prob * ev_when_called - reraise_penalty

    def _estimate_fold_probability(self, ctx, action_type: str, amount: int,
                                    signals: dict, hero_features=None) -> float:
        """Estimate how often opponent folds to this action.

        If ML weights are available (data/fold_model.npz), uses the trained
        model. Falls back to the heuristic formula otherwise.

        Conservative defaults. Fold equity estimates only deviate from
        baseline when reliable evidence exists.

        Blocker-aware: if hero holds key blockers (e.g., As on 3-spade board),
        opponent is less likely to have the nut flush → fold equity increases.
        """
        if action_type in ("fold", "check", "call"):
            return 0.0

        # Try ML model first
        if _ML_ENABLED:
            feat = _extract_fold_features(ctx, action_type, amount, signals, hero_features)
            ml_pred = _predict_fold_ml(feat, ctx, signals)
            if ml_pred is not None:
                return ml_pred

        if action_type == "all_in":
            base = 0.40 if ctx.street == "flop" else 0.30 if ctx.street == "turn" else 0.20
        elif action_type == "raise":
            if ctx.owed > 0:
                multiplier = min(3.0, amount / max(1, ctx.current_bet))
                base = 0.25 + 0.05 * multiplier
            else:
                pot_pct = amount / max(1, ctx.pot)
                if pot_pct < 0.4:
                    base = 0.20
                elif pot_pct < 0.7:
                    base = 0.30
                else:
                    base = 0.38
        else:
            base = 0.25

        # Adjust by street
        if ctx.street == "turn":
            base *= 0.85
        elif ctx.street == "river":
            base *= 0.70

        # Adjust by board texture (wet boards = harder to fold)
        wetness = ctx.board_texture.get("wetness", 0)
        base -= 0.03 * wetness

        # Blocker-aware: tiered blocker effects on fold equity
        if hero_features is not None and ctx.street in ("turn", "river"):
            blockers = getattr(hero_features, 'blocker_features', []) or []
            is_monotone = ctx.board_texture.get("monotone", False)
            # nut_flush_blocker (Ace of flush suit): strongest effect
            if "nut_flush_blocker" in blockers and is_monotone:
                base += 0.10
            elif "high_flush_blocker" in blockers and is_monotone:
                base += 0.06
            elif "nut_flush_blocker" in blockers and wetness >= 2:
                base += 0.06
            elif "high_flush_blocker" in blockers and wetness >= 2:
                base += 0.04
            # weak_flush_blocker: no fold equity adjustment
            if "straight_blocker" in blockers and ctx.board_texture.get("connected", False):
                base += 0.05

        # Adjust by opponent signals (high confidence only)
        if signals.get("hands", 0) >= 6:
            pfr = signals.get("pfr", 0.20)
            if pfr > 0.40:
                base *= 0.80
            elif pfr < 0.12:
                base *= 1.30

        # Fix 5.1-10b: Low-PFR opponent fold-equity discount.
        # Opponents with very low PFR (<0.10) rarely bluff. When they bet,
        # they usually have a real hand and won't fold to our raise.
        # Applies when we are facing a bet (ctx.owed > 0) — the opponent
        # has already shown strength by putting chips in first.
        if signals.get("hands", 0) >= 6:
            pfr = signals.get("pfr", 0.20)
            if pfr < 0.10 and ctx.owed > 0 and action_type in ("raise", "all_in"):
                base *= 0.55  # opponent's bet is value-heavy, won't fold

        # P1 fix: fold_to_3bet only for actual 3bet scenarios
        if ctx.street == "preflop" and ctx.scenario == "face_open" and action_type == "raise":
            fold_to_3bet = signals.get("fold_to_3bet", 0.60)
            if signals.get("hands", 0) >= 8:
                if fold_to_3bet > 0.70:
                    base += 0.08
                elif fold_to_3bet < 0.35:
                    base -= 0.05

        # Multiway: much lower fold equity
        if ctx.active_opponents > 1:
            base *= 0.30 ** (ctx.active_opponents - 1)

        # Fix 5.1-3: River fold-equity realism.
        # Against observed opponents, river all-in fold equity is capped lower
        # because calling ranges are more inelastic on the river.
        if ctx.street == "river" and action_type in ("raise", "all_in"):
            hands = signals.get("hands", 0)
            vpip = signals.get("vpip", 0.30)
            if hands >= 6:
                if vpip > 0.40:  # loose player — calls river light
                    base = min(base, 0.18)
                elif vpip < 0.18:  # nit — folds easily
                    base = min(base, 0.45)
                else:
                    base = min(base, 0.30)  # unknown/regular
            else:
                base = min(base, 0.25)  # no data: conservative

        return max(0.03, min(0.65, base))
