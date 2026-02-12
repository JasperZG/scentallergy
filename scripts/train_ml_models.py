#!/usr/bin/env python
"""
Train ML models for allergen prediction.

Usage:
    python scripts/train_ml_models.py                    # Train all models
    python scripts/train_ml_models.py --model rf         # Train Random Forest only
    python scripts/train_ml_models.py --model xgb        # Train XGBoost only
    python scripts/train_ml_models.py --model nn         # Train Neural Network only
    python scripts/train_ml_models.py --eval-only        # Evaluate existing models
    python scripts/train_ml_models.py --synthetic        # Use synthetic data for testing
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import numpy as np
from sklearn.model_selection import train_test_split

from src.config import settings
from src.ml.features.aggregator import FeatureAggregator
from src.ml.models.random_forest import RandomForestAllergenModel
from src.ml.models.xgboost_model import XGBoostAllergenModel
from src.ml.models.neural_network import NeuralNetworkAllergenModel
from src.ml.models.ensemble import EnsembleAllergenModel
from src.ml.training.data_loader import TrainingDataLoader, create_synthetic_training_data
from src.ml.training.persistence import ModelPersistence
from src.ml.evaluation.evaluator import MLEvaluator


def train_random_forest(X_train, Y_train, X_val, Y_val, class_weights):
    """Train Random Forest model."""
    print("\n" + "=" * 60)
    print("Training Random Forest")
    print("=" * 60)

    rf = RandomForestAllergenModel(
        n_estimators=settings.ml_rf_n_estimators,
        max_depth=settings.ml_rf_max_depth,
        min_samples_split=settings.ml_rf_min_samples_split,
        min_samples_leaf=settings.ml_rf_min_samples_leaf,
        random_state=settings.ml_random_seed,
    )

    rf.fit(X_train, Y_train, X_val, Y_val, class_weights)
    print(f"Trained {len(rf.models)} allergen models")

    return rf


def train_xgboost(X_train, Y_train, X_val, Y_val, class_weights):
    """Train XGBoost model."""
    print("\n" + "=" * 60)
    print("Training XGBoost")
    print("=" * 60)

    try:
        xgb = XGBoostAllergenModel(
            n_estimators=settings.ml_xgb_n_estimators,
            max_depth=settings.ml_xgb_max_depth,
            learning_rate=settings.ml_xgb_learning_rate,
            early_stopping_rounds=settings.ml_xgb_early_stopping,
            random_state=settings.ml_random_seed,
        )

        xgb.fit(X_train, Y_train, X_val, Y_val, class_weights)
        print(f"Trained {len(xgb.models)} allergen models")
        print(f"Skipped {len(xgb._default_predictions)} single-class allergens")

        return xgb
    except ImportError as e:
        print(f"XGBoost not available: {e}")
        return None


def train_neural_network(X_train, Y_train, X_val, Y_val, class_weights):
    """Train Neural Network model."""
    print("\n" + "=" * 60)
    print("Training Neural Network")
    print("=" * 60)

    nn = NeuralNetworkAllergenModel(
        hidden_sizes=[512, 256, 128],
        dropout=settings.ml_nn_dropout,
        learning_rate=settings.ml_nn_learning_rate,
        epochs=settings.ml_nn_epochs,
        batch_size=settings.ml_nn_batch_size,
        patience=settings.ml_nn_patience,
    )

    nn.fit(X_train, Y_train, X_val, Y_val, class_weights)
    print(f"Training completed in {len(nn.training_history)} epochs")

    return nn


def evaluate_models(models, X_test, Y_test, evaluator):
    """Evaluate all trained models."""
    print("\n" + "=" * 60)
    print("Model Evaluation Results")
    print("=" * 60)

    reports = {}

    for name, model in models.items():
        if model is None:
            continue

        report = evaluator.evaluate_model(model, X_test, Y_test)
        reports[name] = report

        print(f"\n{name.upper()}:")
        print(f"  Macro F1:        {report.macro_f1:.3f}")
        print(f"  Macro Precision: {report.macro_precision:.3f}")
        print(f"  Macro Recall:    {report.macro_recall:.3f}")
        print(f"  Macro AUC:       {report.macro_auc:.3f}")

    # Compare models
    if len(reports) > 1:
        print("\n" + "-" * 40)
        print("Model Comparison (sorted by F1):")
        comparison = evaluator.compare_models(
            {k: v for k, v in models.items() if v is not None},
            X_test, Y_test
        )
        print(comparison.to_string(index=False))

    return reports


def main():
    parser = argparse.ArgumentParser(description="Train ML models for allergen prediction")
    parser.add_argument(
        "--model",
        choices=["rf", "xgb", "nn", "all"],
        default="all",
        help="Which model to train",
    )
    parser.add_argument(
        "--eval-only",
        action="store_true",
        help="Only evaluate existing models",
    )
    parser.add_argument(
        "--synthetic",
        action="store_true",
        help="Use synthetic data for testing",
    )
    parser.add_argument(
        "--version",
        default=None,
        help="Model version (default: timestamp)",
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=200,
        help="Number of synthetic samples (if --synthetic)",
    )

    args = parser.parse_args()

    # Generate version string
    version = args.version or datetime.now().strftime("v%Y%m%d_%H%M%S")

    print("=" * 60)
    print("ScentAllergy ML Training Pipeline")
    print("=" * 60)
    print(f"Model version: {version}")
    print(f"Model path: {settings.model_path}")

    # Load or generate data
    if args.synthetic:
        print(f"\nUsing synthetic data ({args.samples} samples)")
        data = create_synthetic_training_data(n_samples=args.samples)
        products = data["products"]
        Y = data["labels"]

        # Feature extraction
        print("Extracting features...")
        agg = FeatureAggregator(
            note_vocab_size=min(settings.ml_note_vocab_size, 100),
            note_position_vocab_size=min(settings.ml_note_position_vocab_size, 50),
        )
        X = agg.fit_transform(products)

        # Split
        X_train, X_temp, Y_train, Y_temp = train_test_split(
            X, Y,
            test_size=settings.ml_test_size + settings.ml_val_size,
            random_state=settings.ml_random_seed,
        )
        X_val, X_test, Y_val, Y_test = train_test_split(
            X_temp, Y_temp,
            test_size=settings.ml_test_size / (settings.ml_test_size + settings.ml_val_size),
            random_state=settings.ml_random_seed,
        )

        # Compute class weights
        from sklearn.utils.class_weight import compute_class_weight
        class_weights = {}
        for j in range(Y_train.shape[1]):
            y_j = Y_train[:, j]
            if len(np.unique(y_j)) > 1:
                cw = compute_class_weight("balanced", classes=np.array([0, 1]), y=y_j)
                class_weights[j] = {0: cw[0], 1: cw[1]}

        feature_names = agg.feature_names
        allergen_names = data["allergen_names"]

    else:
        print("\nLoading data from database...")
        from src.database.connection import get_db

        db = next(get_db())
        loader = TrainingDataLoader(
            db=db,
            test_size=settings.ml_test_size,
            val_size=settings.ml_val_size,
            random_state=settings.ml_random_seed,
        )

        try:
            data = loader.load_all()
            X_train = data["X_train"]
            X_val = data["X_val"]
            X_test = data["X_test"]
            Y_train = data["Y_train"]
            Y_val = data["Y_val"]
            Y_test = data["Y_test"]
            class_weights = data["class_weights"]
            feature_names = data["feature_names"]
            allergen_names = data["allergen_names"]
            agg = loader.feature_aggregator
        except ValueError as e:
            print(f"Error loading data: {e}")
            print("No products with disclosed allergens found in database.")
            print("Use --synthetic flag to train with synthetic data for testing.")
            return 1

    print(f"\nData splits:")
    print(f"  Train: {len(X_train)} samples")
    print(f"  Val:   {len(X_val)} samples")
    print(f"  Test:  {len(X_test)} samples")
    print(f"  Features: {X_train.shape[1]}")

    # Initialize evaluator
    evaluator = MLEvaluator()
    persistence = ModelPersistence(settings.model_path)

    # Train models
    models = {}

    if not args.eval_only:
        if args.model in ["rf", "all"]:
            models["random_forest"] = train_random_forest(
                X_train, Y_train, X_val, Y_val, class_weights
            )

        if args.model in ["xgb", "all"]:
            models["xgboost"] = train_xgboost(
                X_train, Y_train, X_val, Y_val, class_weights
            )

        if args.model in ["nn", "all"]:
            models["neural_network"] = train_neural_network(
                X_train, Y_train, X_val, Y_val, class_weights
            )

        # Build ensemble
        if len([m for m in models.values() if m is not None]) > 1:
            print("\n" + "=" * 60)
            print("Building Ensemble")
            print("=" * 60)

            ensemble = EnsembleAllergenModel()
            for name, model in models.items():
                if model is not None:
                    weight = getattr(settings, f"ml_ensemble_{name.split('_')[0]}_weight", 0.25)
                    if name == "random_forest":
                        weight = settings.ml_ensemble_rf_weight
                    elif name == "xgboost":
                        weight = settings.ml_ensemble_xgb_weight
                    elif name == "neural_network":
                        weight = settings.ml_ensemble_nn_weight
                    ensemble.add_model(name, model, weight)

            # Optimize weights
            print("Optimizing ensemble weights...")
            optimal_weights = ensemble.optimize_weights(X_val, Y_val)
            print(f"Optimized weights: {optimal_weights}")

            models["ensemble"] = ensemble

    # Evaluate
    if models:
        reports = evaluate_models(models, X_test, Y_test, evaluator)

        # Save models
        if not args.eval_only:
            print("\n" + "=" * 60)
            print("Saving Models")
            print("=" * 60)

            # Get metrics for manifest
            metrics = {}
            for name, report in reports.items():
                metrics[name] = {
                    "macro_f1": report.macro_f1,
                    "macro_precision": report.macro_precision,
                    "macro_recall": report.macro_recall,
                    "macro_auc": report.macro_auc,
                }

            # Save config used
            config = {
                "rf_n_estimators": settings.ml_rf_n_estimators,
                "rf_max_depth": settings.ml_rf_max_depth,
                "xgb_n_estimators": settings.ml_xgb_n_estimators,
                "xgb_max_depth": settings.ml_xgb_max_depth,
                "nn_epochs": settings.ml_nn_epochs,
                "synthetic_data": args.synthetic,
            }

            # Get ensemble weights
            if "ensemble" in models:
                ensemble_weights = models["ensemble"].get_weights()
            else:
                ensemble_weights = EnsembleAllergenModel.DEFAULT_WEIGHTS

            # Prepare models dict for saving
            save_models = {
                "random_forest": models.get("random_forest"),
                "xgboost": models.get("xgboost"),
                "neural_network": models.get("neural_network", {}).get_model() if models.get("neural_network") else None,
            }

            # Convert to serializable format
            if save_models["random_forest"]:
                save_models["random_forest"] = save_models["random_forest"].get_models()
            if save_models["xgboost"]:
                save_models["xgboost"] = save_models["xgboost"].get_models()

            # Save feature pipeline
            persistence.save_feature_pipeline(version, agg)

            # Save individual models
            if models.get("random_forest"):
                persistence.save_sklearn_models(
                    version,
                    models["random_forest"].get_models(),
                    "random_forest"
                )

            if models.get("xgboost"):
                persistence.save_sklearn_models(
                    version,
                    models["xgboost"].get_models(),
                    "xgboost"
                )

            if models.get("neural_network") and models["neural_network"].model:
                persistence.save_pytorch_model(
                    version,
                    models["neural_network"].model
                )

            # Save ensemble weights and manifest
            persistence.save_ensemble_weights(version, ensemble_weights)
            persistence.save_manifest(
                version, metrics, config, feature_names, allergen_names
            )

            # Set as latest
            persistence.set_latest_version(version)

            print(f"Models saved to: {settings.model_path}/{version}/")
            print(f"Latest version set to: {version}")

    print("\n" + "=" * 60)
    print("Training Complete!")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
