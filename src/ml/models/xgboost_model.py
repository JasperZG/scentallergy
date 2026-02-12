"""XGBoost model for allergen prediction."""

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

try:
    import xgboost as xgb
    HAS_XGBOOST = True
except ImportError:
    HAS_XGBOOST = False

from src.ml.models.base import BaseAllergenModel


class XGBoostAllergenModel(BaseAllergenModel):
    """
    XGBoost classifier for allergen prediction.

    Trains one XGBClassifier per allergen with early stopping
    on validation data.
    """

    def __init__(
        self,
        n_estimators: int = 200,
        max_depth: int = 10,
        learning_rate: float = 0.05,
        early_stopping_rounds: int = 20,
        random_state: int = 42,
        n_jobs: int = -1,
    ):
        """
        Initialize XGBoost model.

        Args:
            n_estimators: Maximum number of boosting rounds
            max_depth: Maximum tree depth
            learning_rate: Boosting learning rate
            early_stopping_rounds: Rounds without improvement to stop
            random_state: Random seed
            n_jobs: Number of parallel jobs
        """
        super().__init__("xgboost")

        if not HAS_XGBOOST:
            raise ImportError("XGBoost is required. Install with: pip install xgboost")

        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.early_stopping_rounds = early_stopping_rounds
        self.random_state = random_state
        self.n_jobs = n_jobs

        # One classifier per allergen
        self.models: Dict[int, Any] = {}  # xgb.XGBClassifier
        self.best_iterations: Dict[int, int] = {}
        self._default_predictions: Dict[int, float] = {}  # For single-class allergens

    def fit(
        self,
        X_train: pd.DataFrame,
        Y_train: np.ndarray,
        X_val: Optional[pd.DataFrame] = None,
        Y_val: Optional[np.ndarray] = None,
        class_weights: Optional[Dict[int, Dict[int, float]]] = None,
    ) -> "XGBoostAllergenModel":
        """
        Fit one XGBoost classifier per allergen.

        Args:
            X_train: Training features
            Y_train: Training labels (n_samples, 26)
            X_val: Validation features (used for early stopping)
            Y_val: Validation labels
            class_weights: Per-allergen class weights (converted to scale_pos_weight)
        """
        self._feature_names = list(X_train.columns)
        self._default_predictions: Dict[int, float] = {}  # For single-class allergens

        for j in range(self.n_allergens):
            y_train_j = Y_train[:, j]

            # Check if we have both classes
            unique_classes = np.unique(y_train_j)
            if len(unique_classes) < 2:
                # Single class - store default prediction, skip training
                self._default_predictions[j] = float(unique_classes[0])
                continue

            # Calculate scale_pos_weight for imbalance
            neg_count = np.sum(y_train_j == 0)
            pos_count = np.sum(y_train_j == 1)
            scale_pos_weight = neg_count / pos_count if pos_count > 0 else 1.0

            model = xgb.XGBClassifier(
                n_estimators=self.n_estimators,
                max_depth=self.max_depth,
                learning_rate=self.learning_rate,
                scale_pos_weight=scale_pos_weight,
                eval_metric="logloss",
                random_state=self.random_state,
                n_jobs=self.n_jobs,
                verbosity=0,
            )

            # Fit with early stopping if validation data provided
            if X_val is not None and Y_val is not None:
                y_val_j = Y_val[:, j]

                # Only use eval_set if validation has both classes
                if len(np.unique(y_val_j)) >= 2:
                    model.fit(
                        X_train,
                        y_train_j,
                        eval_set=[(X_val, y_val_j)],
                        verbose=False,
                    )
                else:
                    model.fit(X_train, y_train_j)

                # Record best iteration
                if hasattr(model, "best_iteration"):
                    self.best_iterations[j] = model.best_iteration
            else:
                model.fit(X_train, y_train_j)

            self.models[j] = model

        self._is_fitted = True
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """
        Predict probabilities for all allergens.

        Args:
            X: Features

        Returns:
            Probabilities (n_samples, 26)
        """
        if not self._is_fitted:
            raise RuntimeError("Model must be fitted before prediction")

        n_samples = len(X)
        proba = np.zeros((n_samples, self.n_allergens))

        for j in range(self.n_allergens):
            # Check for default prediction (single-class allergens)
            if j in self._default_predictions:
                proba[:, j] = self._default_predictions[j]
                continue

            if j in self.models:
                model = self.models[j]

                # Use best iteration if available
                if j in self.best_iterations:
                    proba_j = model.predict_proba(
                        X, iteration_range=(0, self.best_iterations[j])
                    )
                else:
                    proba_j = model.predict_proba(X)

                # predict_proba returns [P(class=0), P(class=1)]
                if proba_j.shape[1] == 2:
                    proba[:, j] = proba_j[:, 1]
                else:
                    proba[:, j] = proba_j[:, 0]

        return proba

    def get_feature_importance(self) -> Dict[str, Dict[str, float]]:
        """
        Get feature importance for each allergen.

        Uses gain-based importance from XGBoost.

        Returns:
            Dictionary mapping allergen_name -> {feature_name: importance}
        """
        if not self._is_fitted:
            raise RuntimeError("Model must be fitted first")

        importance = {}

        for j, allergen_name in enumerate(self.ALLERGEN_NAMES):
            if j in self.models:
                model = self.models[j]

                # Get feature importance (gain)
                importance_values = model.feature_importances_
                feature_importance = dict(
                    zip(self._feature_names, importance_values)
                )
                importance[allergen_name] = feature_importance

        return importance

    def get_models(self) -> Dict[int, Any]:
        """Get the underlying XGBoost models."""
        return self.models

    def set_models(self, models: Dict[int, Any]) -> None:
        """Set the underlying XGBoost models (for loading)."""
        self.models = models
        self._is_fitted = True
