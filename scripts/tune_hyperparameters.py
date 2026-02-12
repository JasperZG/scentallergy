#!/usr/bin/env python
"""
Hyperparameter tuning for ML models.

Usage:
    python scripts/tune_hyperparameters.py              # Tune all models
    python scripts/tune_hyperparameters.py --model rf   # Tune Random Forest only
    python scripts/tune_hyperparameters.py --quick      # Quick tuning (fewer iterations)
"""

import argparse
import sys
from pathlib import Path
from itertools import product

import numpy as np
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.metrics import f1_score, make_scorer

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.config import settings
from src.database.connection import get_db
from src.ml.training.data_loader import TrainingDataLoader


def tune_random_forest(X_train, Y_train, quick=False):
    """Tune Random Forest hyperparameters."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.multioutput import MultiOutputClassifier

    print("\n" + "=" * 60)
    print("Tuning Random Forest")
    print("=" * 60)

    if quick:
        param_grid = {
            'n_estimators': [100, 200],
            'max_depth': [15, 25],
            'min_samples_split': [5, 10],
            'min_samples_leaf': [3, 5],
        }
    else:
        param_grid = {
            'n_estimators': [100, 150, 200, 300],
            'max_depth': [10, 15, 20, 25, 30],
            'min_samples_split': [5, 10, 15],
            'min_samples_leaf': [2, 3, 5, 8],
        }

    # Generate all combinations
    keys = list(param_grid.keys())
    combinations = list(product(*param_grid.values()))

    print(f"Testing {len(combinations)} parameter combinations...")

    best_score = 0
    best_params = None
    results = []

    # Use first allergen column for tuning (most common: Linalool)
    y_single = Y_train[:, 17]  # Linalool index

    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)

    for i, values in enumerate(combinations):
        params = dict(zip(keys, values))

        clf = RandomForestClassifier(
            **params,
            class_weight='balanced',
            random_state=42,
            n_jobs=-1
        )

        try:
            scores = cross_val_score(
                clf, X_train, y_single,
                cv=cv,
                scoring='f1',
                n_jobs=-1
            )
            mean_score = scores.mean()

            results.append((params, mean_score))

            if mean_score > best_score:
                best_score = mean_score
                best_params = params
                print(f"  [{i+1}/{len(combinations)}] New best: F1={mean_score:.4f} - {params}")
            elif (i + 1) % 10 == 0:
                print(f"  [{i+1}/{len(combinations)}] Current best: F1={best_score:.4f}")

        except Exception as e:
            print(f"  Error with {params}: {e}")

    print(f"\nBest Random Forest params: {best_params}")
    print(f"Best F1 score: {best_score:.4f}")

    return best_params, best_score


def tune_xgboost(X_train, Y_train, quick=False):
    """Tune XGBoost hyperparameters."""
    try:
        from xgboost import XGBClassifier
    except ImportError:
        print("XGBoost not installed, skipping...")
        return None, 0

    print("\n" + "=" * 60)
    print("Tuning XGBoost")
    print("=" * 60)

    if quick:
        param_grid = {
            'n_estimators': [100, 200],
            'max_depth': [5, 10],
            'learning_rate': [0.05, 0.1],
            'subsample': [0.8, 1.0],
        }
    else:
        param_grid = {
            'n_estimators': [100, 150, 200, 300],
            'max_depth': [5, 8, 10, 15],
            'learning_rate': [0.01, 0.05, 0.1, 0.15],
            'subsample': [0.7, 0.8, 0.9, 1.0],
            'colsample_bytree': [0.7, 0.8, 1.0],
        }

    keys = list(param_grid.keys())
    combinations = list(product(*param_grid.values()))

    print(f"Testing {len(combinations)} parameter combinations...")

    best_score = 0
    best_params = None

    y_single = Y_train[:, 17]  # Linalool
    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)

    for i, values in enumerate(combinations):
        params = dict(zip(keys, values))

        # Calculate scale_pos_weight for imbalanced classes
        n_pos = y_single.sum()
        n_neg = len(y_single) - n_pos
        scale_pos_weight = n_neg / n_pos if n_pos > 0 else 1

        clf = XGBClassifier(
            **params,
            scale_pos_weight=scale_pos_weight,
            random_state=42,
            use_label_encoder=False,
            eval_metric='logloss',
            verbosity=0
        )

        try:
            scores = cross_val_score(
                clf, X_train, y_single,
                cv=cv,
                scoring='f1',
                n_jobs=-1
            )
            mean_score = scores.mean()

            if mean_score > best_score:
                best_score = mean_score
                best_params = params
                print(f"  [{i+1}/{len(combinations)}] New best: F1={mean_score:.4f} - {params}")
            elif (i + 1) % 20 == 0:
                print(f"  [{i+1}/{len(combinations)}] Current best: F1={best_score:.4f}")

        except Exception as e:
            pass  # Skip errors silently for speed

    print(f"\nBest XGBoost params: {best_params}")
    print(f"Best F1 score: {best_score:.4f}")

    return best_params, best_score


def tune_neural_network(X_train, Y_train, X_val, Y_val, quick=False):
    """Tune Neural Network hyperparameters."""
    import torch
    import torch.nn as nn
    from torch.utils.data import DataLoader, TensorDataset

    print("\n" + "=" * 60)
    print("Tuning Neural Network")
    print("=" * 60)

    if quick:
        param_grid = {
            'hidden_sizes': [[256, 128], [512, 256, 128]],
            'dropout': [0.2, 0.4],
            'learning_rate': [0.001, 0.0005],
            'batch_size': [32, 64],
        }
    else:
        param_grid = {
            'hidden_sizes': [[256, 128], [512, 256], [512, 256, 128], [256, 128, 64]],
            'dropout': [0.2, 0.3, 0.4, 0.5],
            'learning_rate': [0.001, 0.0005, 0.0001],
            'batch_size': [16, 32, 64],
        }

    keys = list(param_grid.keys())
    combinations = list(product(*param_grid.values()))

    print(f"Testing {len(combinations)} parameter combinations...")

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")

    best_score = 0
    best_params = None

    X_train_t = torch.FloatTensor(X_train.values if hasattr(X_train, 'values') else X_train)
    Y_train_t = torch.FloatTensor(Y_train)
    X_val_t = torch.FloatTensor(X_val.values if hasattr(X_val, 'values') else X_val)
    Y_val_t = torch.FloatTensor(Y_val)

    input_size = X_train_t.shape[1]
    output_size = Y_train_t.shape[1]

    for i, values in enumerate(combinations):
        params = dict(zip(keys, values))

        # Build model
        layers = []
        prev_size = input_size
        for hidden_size in params['hidden_sizes']:
            layers.extend([
                nn.Linear(prev_size, hidden_size),
                nn.ReLU(),
                nn.BatchNorm1d(hidden_size),
                nn.Dropout(params['dropout'])
            ])
            prev_size = hidden_size
        layers.append(nn.Linear(prev_size, output_size))
        layers.append(nn.Sigmoid())

        model = nn.Sequential(*layers).to(device)

        optimizer = torch.optim.Adam(model.parameters(), lr=params['learning_rate'])
        criterion = nn.BCELoss()

        train_dataset = TensorDataset(X_train_t, Y_train_t)
        train_loader = DataLoader(train_dataset, batch_size=params['batch_size'], shuffle=True)

        # Quick training (30 epochs)
        model.train()
        for epoch in range(30):
            for batch_X, batch_Y in train_loader:
                batch_X, batch_Y = batch_X.to(device), batch_Y.to(device)
                optimizer.zero_grad()
                outputs = model(batch_X)
                loss = criterion(outputs, batch_Y)
                loss.backward()
                optimizer.step()

        # Evaluate
        model.eval()
        with torch.no_grad():
            val_pred = model(X_val_t.to(device)).cpu().numpy()
            val_pred_binary = (val_pred > 0.5).astype(int)

            # Macro F1
            f1_scores = []
            for j in range(output_size):
                if Y_val[:, j].sum() > 0:
                    f1 = f1_score(Y_val[:, j], val_pred_binary[:, j], zero_division=0)
                    f1_scores.append(f1)
            mean_score = np.mean(f1_scores) if f1_scores else 0

        if mean_score > best_score:
            best_score = mean_score
            best_params = params
            print(f"  [{i+1}/{len(combinations)}] New best: F1={mean_score:.4f} - {params}")
        elif (i + 1) % 5 == 0:
            print(f"  [{i+1}/{len(combinations)}] Current best: F1={best_score:.4f}")

    print(f"\nBest Neural Network params: {best_params}")
    print(f"Best F1 score: {best_score:.4f}")

    return best_params, best_score


def main():
    parser = argparse.ArgumentParser(description="Tune ML model hyperparameters")
    parser.add_argument(
        "--model",
        choices=["rf", "xgb", "nn", "all"],
        default="all",
        help="Which model to tune",
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Quick tuning with fewer iterations",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("Hyperparameter Tuning")
    print("=" * 60)

    # Load data
    print("\nLoading data...")
    db = next(get_db())
    loader = TrainingDataLoader(
        db=db,
        test_size=settings.ml_test_size,
        val_size=settings.ml_val_size,
        random_state=settings.ml_random_seed,
    )

    data = loader.load_all()
    X_train = data["X_train"]
    Y_train = data["Y_train"]
    X_val = data["X_val"]
    Y_val = data["Y_val"]

    print(f"Training samples: {len(X_train)}")
    print(f"Validation samples: {len(X_val)}")
    print(f"Features: {X_train.shape[1]}")

    results = {}

    if args.model in ["rf", "all"]:
        rf_params, rf_score = tune_random_forest(X_train, Y_train, args.quick)
        results["random_forest"] = {"params": rf_params, "score": rf_score}

    if args.model in ["xgb", "all"]:
        xgb_params, xgb_score = tune_xgboost(X_train, Y_train, args.quick)
        results["xgboost"] = {"params": xgb_params, "score": xgb_score}

    if args.model in ["nn", "all"]:
        nn_params, nn_score = tune_neural_network(X_train, Y_train, X_val, Y_val, args.quick)
        results["neural_network"] = {"params": nn_params, "score": nn_score}

    # Print summary
    print("\n" + "=" * 60)
    print("TUNING RESULTS SUMMARY")
    print("=" * 60)

    for model_name, result in results.items():
        if result["params"]:
            print(f"\n{model_name.upper()}:")
            print(f"  Best F1: {result['score']:.4f}")
            print(f"  Params: {result['params']}")

    # Print config update suggestions
    print("\n" + "=" * 60)
    print("SUGGESTED CONFIG UPDATES")
    print("=" * 60)

    if "random_forest" in results and results["random_forest"]["params"]:
        p = results["random_forest"]["params"]
        print(f"""
# Random Forest
ml_rf_n_estimators: int = {p.get('n_estimators', 150)}
ml_rf_max_depth: int = {p.get('max_depth', 20)}
ml_rf_min_samples_split: int = {p.get('min_samples_split', 10)}
ml_rf_min_samples_leaf: int = {p.get('min_samples_leaf', 5)}
""")

    if "xgboost" in results and results["xgboost"]["params"]:
        p = results["xgboost"]["params"]
        print(f"""
# XGBoost
ml_xgb_n_estimators: int = {p.get('n_estimators', 200)}
ml_xgb_max_depth: int = {p.get('max_depth', 10)}
ml_xgb_learning_rate: float = {p.get('learning_rate', 0.05)}
""")

    if "neural_network" in results and results["neural_network"]["params"]:
        p = results["neural_network"]["params"]
        print(f"""
# Neural Network
ml_nn_dropout: float = {p.get('dropout', 0.3)}
ml_nn_learning_rate: float = {p.get('learning_rate', 0.001)}
ml_nn_batch_size: int = {p.get('batch_size', 32)}
# hidden_sizes: {p.get('hidden_sizes', [512, 256, 128])}
""")

    return 0


if __name__ == "__main__":
    sys.exit(main())
