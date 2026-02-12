"""Random Forest model for allergen prediction."""

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from src.ml.models.base import BaseAllergenModel


class RandomForestAllergenModel(BaseAllergenModel):
    """
    Random Forest classifier for allergen prediction.

    Trains one RandomForestClassifier per allergen to handle
    the multi-label classification problem.
    """

    def __init__(
        self,
        n_estimators: int = 150,
        max_depth: int = 20,
        min_samples_split: int = 10,
        min_samples_leaf: int = 5,
        random_state: int = 42,
        n_jobs: int = -1,
    ):
        """
        Initialize Random Forest model.

        Args:
            n_estimators: Number of trees in forest
            max_depth: Maximum depth of trees
            min_samples_split: Minimum samples required to split
            min_samples_leaf: Minimum samples required at leaf
            random_state: Random seed
            n_jobs: Number of parallel jobs (-1 for all cores)
        """
        super().__init__("random_forest")

        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf
        self.random_state = random_state
        self.n_jobs = n_jobs

        # One classifier per allergen
        self.models: Dict[int, RandomForestClassifier] = {}

    def fit(
        self,
        X_train: pd.DataFrame,
        Y_train: np.ndarray,
        X_val: Optional[pd.DataFrame] = None,
        Y_val: Optional[np.ndarray] = None,
        class_weights: Optional[Dict[int, Dict[int, float]]] = None,
    ) -> "RandomForestAllergenModel":
        """
        Fit one Random Forest per allergen.

        Args:
            X_train: Training features
            Y_train: Training labels (n_samples, 26)
            X_val: Optional validation features (not used by RF)
            Y_val: Optional validation labels (not used by RF)
            class_weights: Per-allergen class weights
        """
        self._feature_names = list(X_train.columns)

        for j in range(self.n_allergens):
            y_j = Y_train[:, j]

            # Get class weight for this allergen
            weight_dict = None
            if class_weights and j in class_weights:
                weight_dict = class_weights[j]

            model = RandomForestClassifier(
                n_estimators=self.n_estimators,
                max_depth=self.max_depth,
                min_samples_split=self.min_samples_split,
                min_samples_leaf=self.min_samples_leaf,
                class_weight=weight_dict,
                random_state=self.random_state,
                n_jobs=self.n_jobs,
            )

            model.fit(X_train, y_j)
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
            if j in self.models:
                model = self.models[j]
                # predict_proba returns [P(class=0), P(class=1)]
                proba_j = model.predict_proba(X)

                # Handle case where model only saw one class
                if proba_j.shape[1] == 2:
                    proba[:, j] = proba_j[:, 1]
                else:
                    # Only one class in training
                    proba[:, j] = proba_j[:, 0] if model.classes_[0] == 1 else 0.0

        return proba

    def get_feature_importance(self) -> Dict[str, Dict[str, float]]:
        """
        Get feature importance for each allergen.

        Returns:
            Dictionary mapping allergen_name -> {feature_name: importance}
        """
        if not self._is_fitted:
            raise RuntimeError("Model must be fitted first")

        importance = {}

        for j, allergen_name in enumerate(self.ALLERGEN_NAMES):
            if j in self.models:
                model = self.models[j]
                feature_importance = dict(
                    zip(self._feature_names, model.feature_importances_)
                )
                importance[allergen_name] = feature_importance

        return importance

    def get_models(self) -> Dict[int, RandomForestClassifier]:
        """Get the underlying sklearn models."""
        return self.models

    def set_models(self, models: Dict[int, RandomForestClassifier]) -> None:
        """Set the underlying sklearn models (for loading)."""
        self.models = models
        self._is_fitted = True
