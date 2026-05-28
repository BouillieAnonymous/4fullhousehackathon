"""Train a fold-probability model from collected samples and export .npz weights.

Input: data/training/fold_samples.json (from collect_training_data.py)
Output: data/fold_model_coef.npz, data/fold_model_intercept.npz (for LogisticRegression)
  or: data/fold_model_layers.npz (for MLPClassifier)

The weights are designed for runtime inference with pure numpy.dot + sigmoid,
requiring zero ML framework imports at inference time.

Usage:
    python scripts/train_fold_model.py --input data/training/fold_samples.json
    python scripts/train_fold_model.py --input data/training/fold_samples.json --model mlp
"""

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.metrics import roc_auc_score, brier_score_loss, log_loss
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
BOTS_DIR = ROOT / "docs" / "official-fullhouse-engine" / "bots"


def load_samples(input_path):
    """Load and validate fold samples from JSON."""
    data = json.loads(Path(input_path).read_text(encoding="utf-8"))
    samples = data.get("samples", [])
    stats = data.get("statistics", {})
    print(f"Loaded {len(samples)} samples from {input_path}")
    print(f"  Fold rate: {stats.get('fold_rate', 0):.3f}")
    return samples


def build_features_and_labels(samples):
    """Convert sample dicts to numpy feature matrix and label vector.

    Feature engineering mirrors what the bot sees at decision time.
    """
    X_list = []
    y_list = []
    skipped = 0

    for s in samples:
        try:
            feat = feature_vector(s)
            X_list.append(feat)
            y_list.append(1 if s["opponent_folded"] else 0)
        except Exception:
            skipped += 1

    if skipped:
        print(f"  Skipped {skipped} samples with missing features")

    X = np.array(X_list, dtype=np.float64)
    y = np.array(y_list, dtype=np.int32)
    print(f"  Feature matrix: {X.shape}, labels: {y.shape}")
    print(f"  Positive class (fold): {y.sum()} ({100*y.sum()/len(y):.1f}%)")
    return X, y


def feature_vector(sample):
    """Encode a single sample into a 20-dim feature vector.

    Mirrors the feature extraction that will happen at runtime in ev_engine.py.
    """
    street = sample.get("street", "flop")
    pot = max(1, sample.get("pot", 100))
    amount = max(1, sample.get("amount", 100))
    owed = sample.get("owed", 0)
    blockers = sample.get("blockers", []) or []

    feat = [
        # Street one-hot (4 dims)
        1.0 if street == "preflop" else 0.0,
        1.0 if street == "flop" else 0.0,
        1.0 if street == "turn" else 0.0,
        1.0 if street == "river" else 0.0,
        # Bet sizing
        math.log(amount / pot),
        # Situation
        1.0 if owed > 0 else 0.0,           # is_facing_bet
        float(sample.get("wetness", 0)),     # 0-3
        1.0 if sample.get("monotone") else 0.0,
        1.0 if sample.get("connected") else 0.0,
        # Blockers
        1.0 if "nut_flush_blocker" in blockers else 0.0,
        1.0 if "high_flush_blocker" in blockers else 0.0,
        1.0 if "straight_blocker" in blockers else 0.0,
        # Opponent profile
        sample.get("opponent_vpip", 0.30),
        sample.get("opponent_pfr", 0.20),
        math.log(sample.get("opponent_hands", 0) + 1),
        sample.get("opponent_fold_to_3bet", 0.60),
        # Context
        float(sample.get("active_opponents", 1)),
        1.0 if sample.get("is_limp_pot") else 0.0,
        # Scenario (simplified)
        1.0 if sample.get("scenario") == "face_open" else 0.0,
        1.0 if sample.get("scenario") in ("face_3bet", "face_4bet_plus") else 0.0,
    ]
    return feat


FEATURE_NAMES = [
    "street_preflop", "street_flop", "street_turn", "street_river",
    "log_amount_pot_ratio", "is_facing_bet", "wetness", "monotone",
    "connected", "blocker_nut_flush", "blocker_high_flush",
    "blocker_straight", "opponent_vpip", "opponent_pfr",
    "log_opponent_hands", "opponent_fold_to_3bet", "active_opponents",
    "is_limp_pot", "scenario_face_open", "scenario_face_3bet_plus",
]


def train_logistic(X, y):
    """Train a LogisticRegression model. Best for small datasets and interpretability."""
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Grid search for regularization strength
    best_auc = 0
    best_model = None
    for C in [0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0]:
        model = LogisticRegression(C=C, max_iter=2000, class_weight="balanced", random_state=42)
        model.fit(X_train_scaled, y_train)
        y_prob = model.predict_proba(X_test_scaled)[:, 1]
        auc = roc_auc_score(y_test, y_prob)
        if auc > best_auc:
            best_auc = auc
            best_model = model

    model = best_model
    y_prob = model.predict_proba(X_test_scaled)[:, 1]
    y_pred = model.predict(X_test_scaled)

    metrics = {
        "model": "LogisticRegression",
        "C": model.C,
        "auc": roc_auc_score(y_test, y_prob),
        "brier": brier_score_loss(y_test, y_prob),
        "log_loss": log_loss(y_test, y_prob),
        "train_accuracy": model.score(X_train_scaled, y_train),
        "test_accuracy": model.score(X_test_scaled, y_test),
    }

    # Cross-validation
    cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=5, scoring="roc_auc")
    metrics["cv_auc_mean"] = cv_scores.mean()
    metrics["cv_auc_std"] = cv_scores.std()

    # Export weights
    output = {
        "coef": model.coef_.astype(np.float32),
        "intercept": model.intercept_.astype(np.float32),
        "scaler_mean": scaler.mean_.astype(np.float32),
        "scaler_scale": scaler.scale_.astype(np.float32),
        "feature_names": FEATURE_NAMES,
        "metrics": {k: float(v) if isinstance(v, (np.floating, np.integer)) else v
                    for k, v in metrics.items()},
    }
    return output, metrics


def train_mlp(X, y):
    """Train a small MLP for potentially better non-linear decision boundary."""
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    model = MLPClassifier(
        hidden_layer_sizes=(16, 8),
        activation="relu",
        alpha=0.01,
        max_iter=2000,
        early_stopping=True,
        validation_fraction=0.15,
        random_state=42,
    )
    model.fit(X_train_scaled, y_train)

    y_prob = model.predict_proba(X_test_scaled)[:, 1]

    metrics = {
        "model": "MLPClassifier(16,8)",
        "auc": roc_auc_score(y_test, y_prob),
        "brier": brier_score_loss(y_test, y_prob),
        "log_loss": log_loss(y_test, y_prob),
        "train_accuracy": model.score(X_train_scaled, y_train),
        "test_accuracy": model.score(X_test_scaled, y_test),
        "n_iter": model.n_iter_,
    }

    # Export weights: each layer = (weights, biases)
    layers = []
    for i, (coef, intercept) in enumerate(zip(model.coefs_, model.intercepts_)):
        layers.append({
            f"w{i}": coef.astype(np.float32),
            f"b{i}": intercept.astype(np.float32),
        })

    output = {
        "layers": layers,
        "n_features": X.shape[1],
        "activation": "relu",
        "scaler_mean": scaler.mean_.astype(np.float32),
        "scaler_scale": scaler.scale_.astype(np.float32),
        "feature_names": FEATURE_NAMES,
        "metrics": {k: float(v) if isinstance(v, (np.floating, np.integer)) else v
                    for k, v in metrics.items()},
    }
    return output, metrics


def train_gbdt(X, y):
    """Train a HistGradientBoostingClassifier - good with feature interactions.

    Note: sklearn's HistGradientBoostingClassifier can't be exported as .npz
    for pure-numpy inference. We'd need to use ONNX or a custom tree interpreter.
    Exporting as sklearn pipeline for now (requires sklearn at runtime).
    """
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = HistGradientBoostingClassifier(
        max_iter=200,
        max_depth=4,
        learning_rate=0.05,
        early_stopping=True,
        validation_fraction=0.15,
        random_state=42,
    )
    model.fit(X_train, y_train)

    y_prob = model.predict_proba(X_test)[:, 1]

    metrics = {
        "model": "HistGradientBoostingClassifier",
        "auc": roc_auc_score(y_test, y_prob),
        "brier": brier_score_loss(y_test, y_prob),
        "log_loss": log_loss(y_test, y_prob),
        "train_accuracy": model.score(X_train, y_train),
        "test_accuracy": model.score(X_test, y_test),
    }
    return None, metrics  # Can't easily export as .npz


def compare_baseline(samples):
    """Compare ML models against the current heuristic formula.

    The baseline is the bot's own predicted fold probability (what the
    heuristic formula would output). We compute how well it predicts
    actual fold outcomes.
    """
    y_true = []
    y_pred_heuristic = []

    for s in samples:
        y_true.append(1 if s.get("opponent_folded") else 0)
        y_pred_heuristic.append(s.get("predicted_fold_prob", 0.25))

    y_true = np.array(y_true)
    y_pred_heuristic = np.array(y_pred_heuristic)

    auc = roc_auc_score(y_true, y_pred_heuristic)
    brier = brier_score_loss(y_true, y_pred_heuristic)

    print(f"\n  Baseline (current heuristic formula):")
    print(f"    AUC:   {auc:.4f}")
    print(f"    Brier: {brier:.4f}")
    return {"auc": auc, "brier": brier}


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Train fold probability model")
    parser.add_argument("--input", type=str, required=True, help="Path to fold_samples.json")
    parser.add_argument("--model", type=str, default="lr",
                        choices=["lr", "mlp", "gbdt", "all"],
                        help="Model type to train")
    parser.add_argument("--bot", type=str, default="mybot_5_2",
                        help="Bot name for weight export path (e.g. mybot_5_2)")
    args = parser.parse_args()

    DATA_DIR = BOTS_DIR / args.bot / "data"

    samples = load_samples(args.input)
    if not samples:
        print("ERROR: No samples found")
        return 1

    X, y = build_features_and_labels(samples)

    # Baseline
    baseline = compare_baseline(samples)

    models_to_train = ["lr", "mlp", "gbdt"] if args.model == "all" else [args.model]
    results = {}

    for model_name in models_to_train:
        print(f"\n{'='*60}")
        print(f"Training: {model_name}")
        print(f"{'='*60}")

        if model_name == "lr":
            output, metrics = train_logistic(X, y)
        elif model_name == "mlp":
            output, metrics = train_mlp(X, y)
        elif model_name == "gbdt":
            output, metrics = train_gbdt(X, y)

        results[model_name] = metrics

        # Print metrics
        for k, v in metrics.items():
            if isinstance(v, float):
                print(f"  {k:25s}: {v:.4f}")
            else:
                print(f"  {k:25s}: {v}")

        # Export .npz weights
        if output:
            out_dir = DATA_DIR
            out_dir.mkdir(parents=True, exist_ok=True)

            if model_name == "lr":
                # Save as separate files for simple loading
                np.savez_compressed(out_dir / "fold_model_coef.npz",
                                    coef=output["coef"])
                np.savez_compressed(out_dir / "fold_model_intercept.npz",
                                    intercept=output["intercept"])
                np.savez_compressed(out_dir / "fold_model_scaler.npz",
                                    mean=output["scaler_mean"],
                                    scale=output["scaler_scale"])
                # Also save a combined file with metadata
                np.savez_compressed(out_dir / "fold_model.npz",
                                    coef=output["coef"],
                                    intercept=output["intercept"],
                                    scaler_mean=output["scaler_mean"],
                                    scaler_scale=output["scaler_scale"],
                                    feature_names=np.array(output["feature_names"]))
                print(f"\n  Weights exported to {out_dir}/fold_model_*.npz")

            elif model_name == "mlp":
                np.savez_compressed(out_dir / "fold_model_mlp.npz",
                                    **{f"w{i}": layer[f"w{i}"] for i, layer in enumerate(output["layers"])},
                                    **{f"b{i}": layer[f"b{i}"] for i, layer in enumerate(output["layers"])},
                                    scaler_mean=output["scaler_mean"],
                                    scaler_scale=output["scaler_scale"],
                                    n_layers=np.array(len(output["layers"])),
                                    feature_names=np.array(output["feature_names"]))
                print(f"\n  Weights exported to {out_dir}/fold_model_mlp.npz")

            # Save metrics
            metrics_path = out_dir / "fold_model_metrics.json"
            metrics_path.write_text(json.dumps({
                "baseline": {k: float(v) if isinstance(v, (np.floating, np.integer)) else v
                            for k, v in baseline.items()},
                **{k: {kk: float(vv) if isinstance(vv, (np.floating, np.integer)) else vv
                       for kk, vv in v.items()}
                   for k, v in results.items()},
            }, indent=2), encoding="utf-8")

    # Summary
    print(f"\n{'='*60}")
    print("Summary")
    print(f"{'='*60}")
    print(f"{'Model':<30s} {'AUC':>8s} {'Brier':>8s}")
    print(f"{'-'*48}")
    print(f"{'baseline (heuristic)':<30s} {baseline['auc']:>8.4f} {baseline['brier']:>8.4f}")
    for name, m in results.items():
        print(f"{name:<30s} {m['auc']:>8.4f} {m['brier']:>8.4f}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
