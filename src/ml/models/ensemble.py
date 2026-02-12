"""Ensemble model combining multiple predictors."""

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from src.ml.models.base import BaseAllergenModel


class EnsembleAllergenModel(BaseAllergenModel):
    """
    Ensemble model that combines predictions from multiple models.

    Supports weighted averaging of:
    - Random Forest
    - XGBoost
    - Neural Network
    - Rule-based predictions

    Weights can be global or per-allergen optimized.
    """

    DEFAULT_WEIGHTS = {
        "random_forest": 0.25,
        "xgboost": 0.25,
        "neural_network": 0.30,
        "rule_based": 0.20,
    }

    def __init__(
        self,
        weights: Optional[Dict[str, float]] = None,
        models: Optional[Dict[str, BaseAllergenModel]] = None,
        rule_predictor: Optional[Any] = None,
    ):
        """
        Initialize ensemble model.

        Args:
            weights: Model weights (should sum to 1.0)
            models: Dictionary of trained models
            rule_predictor: Optional RuleBasedPredictor instance
        """
        super().__init__("ensemble")

        self.weights = weights or self.DEFAULT_WEIGHTS.copy()
        self.models = models or {}
        self.rule_predictor = rule_predictor

        # Per-allergen optimized weights (if different from global)
        self.per_allergen_weights: Dict[int, Dict[str, float]] = {}

    def add_model(self, name: str, model: BaseAllergenModel, weight: float) -> None:
        """
        Add a model to the ensemble.

        Args:
            name: Model name (random_forest, xgboost, neural_network)
            model: Trained model instance
            weight: Model weight
        """
        self.models[name] = model
        self.weights[name] = weight

    def set_rule_predictor(self, predictor: Any) -> None:
        """Set the rule-based predictor."""
        self.rule_predictor = predictor

    def fit(
        self,
        X_train: pd.DataFrame,
        Y_train: np.ndarray,
        X_val: Optional[pd.DataFrame] = None,
        Y_val: Optional[np.ndarray] = None,
        class_weights: Optional[Dict[int, Dict[int, float]]] = None,
    ) -> "EnsembleAllergenModel":
        """
        Fit all component models.

        Note: Usually models are trained separately and added to ensemble.
        This method trains all models if they haven't been fitted yet.

        Args:
            X_train: Training features
            Y_train: Training labels
            X_val: Validation features
            Y_val: Validation labels
            class_weights: Per-allergen class weights
        """
        self._feature_names = list(X_train.columns)

        for name, model in self.models.items():
            if not model.is_fitted:
                model.fit(X_train, Y_train, X_val, Y_val, class_weights)

        self._is_fitted = True
        return self

    def _get_rule_predictions(
        self, X: pd.DataFrame, products: Optional[List[Any]] = None
    ) -> np.ndarray:
        """
        Get predictions from rule-based engine.

        Args:
            X: Feature DataFrame (may contain original product data)
            products: Optional list of product objects/dicts

        Returns:
            Rule-based probabilities (n_samples, 26)
        """
        n_samples = len(X)
        proba = np.zeros((n_samples, self.n_allergens))

        if self.rule_predictor is None:
            return proba

        # Try to extract rule predictions from features
        # (if RuleHybridFeatureExtractor was used)
        for j, allergen_name in enumerate(self.ALLERGEN_NAMES):
            safe_name = allergen_name.lower().replace(" ", "_").replace("-", "_")
            col_name = f"rule_prob_{safe_name}"

            if col_name in X.columns:
                proba[:, j] = X[col_name].values

        return proba

    def predict_proba(
        self,
        X: pd.DataFrame,
        products: Optional[List[Any]] = None,
        use_per_allergen_weights: bool = True,
    ) -> np.ndarray:
        """
        Predict probabilities using weighted ensemble.

        Args:
            X: Features
            products: Optional product objects (for rule predictor)
            use_per_allergen_weights: Use optimized per-allergen weights if available

        Returns:
            Ensemble probabilities (n_samples, 26)
        """
        if not self._is_fitted and len(self.models) == 0:
            raise RuntimeError("Ensemble has no fitted models")

        n_samples = len(X)
        ensemble_proba = np.zeros((n_samples, self.n_allergens))

        # Collect predictions from each model
        model_predictions = {}

        for name, model in self.models.items():
            if model.is_fitted:
                model_predictions[name] = model.predict_proba(X)

        # Get rule-based predictions
        if self.rule_predictor is not None or "rule_prob_limonene" in X.columns:
            model_predictions["rule_based"] = self._get_rule_predictions(X, products)

        # Combine predictions
        for j in range(self.n_allergens):
            # Get weights for this allergen
            if use_per_allergen_weights and j in self.per_allergen_weights:
                weights = self.per_allergen_weights[j]
            else:
                weights = self.weights

            # Weighted average
            total_weight = 0.0
            weighted_sum = np.zeros(n_samples)

            for name, proba in model_predictions.items():
                weight = weights.get(name, 0.0)
                if weight > 0:
                    weighted_sum += weight * proba[:, j]
                    total_weight += weight

            if total_weight > 0:
                ensemble_proba[:, j] = weighted_sum / total_weight

        return ensemble_proba

    def optimize_weights(
        self,
        X_val: pd.DataFrame,
        Y_val: np.ndarray,
        metric: str = "f1",
    ) -> Dict[str, float]:
        """
        Optimize ensemble weights on validation set.

        Uses grid search over weight combinations.

        Args:
            X_val: Validation features
            Y_val: Validation labels
            metric: Optimization metric ('f1', 'precision', 'recall')

        Returns:
            Optimized weights
        """
        from sklearn.metrics import f1_score, precision_score, recall_score

        # Collect model predictions
        model_predictions = {}
        for name, model in self.models.items():
            if model.is_fitted:
                model_predictions[name] = model.predict_proba(X_val)

        if "rule_prob_limonene" in X_val.columns:
            model_predictions["rule_based"] = self._get_rule_predictions(X_val)

        if len(model_predictions) < 2:
            return self.weights

        # Grid search over weights
        model_names = list(model_predictions.keys())
        best_weights = self.weights.copy()
        best_score = 0.0

        # Simple grid search (5 values per model)
        weight_options = [0.0, 0.25, 0.5, 0.75, 1.0]

        from itertools import product as cart_product

        for weight_combo in cart_product(*[weight_options] * len(model_names)):
            # Normalize weights
            total = sum(weight_combo)
            if total == 0:
                continue

            weights = {
                name: w / total
                for name, w in zip(model_names, weight_combo)
            }

            # Compute ensemble prediction
            ensemble_proba = np.zeros_like(Y_val, dtype=float)
            for name, proba in model_predictions.items():
                ensemble_proba += weights[name] * proba

            Y_pred = (ensemble_proba >= 0.5).astype(int)

            # Compute metric
            if metric == "f1":
                score = f1_score(Y_val, Y_pred, average="macro", zero_division=0)
            elif metric == "precision":
                score = precision_score(Y_val, Y_pred, average="macro", zero_division=0)
            elif metric == "recall":
                score = recall_score(Y_val, Y_pred, average="macro", zero_division=0)
            else:
                score = f1_score(Y_val, Y_pred, average="macro", zero_division=0)

            if score > best_score:
                best_score = score
                best_weights = weights

        self.weights = best_weights
        return best_weights

    def optimize_per_allergen_weights(
        self,
        X_val: pd.DataFrame,
        Y_val: np.ndarray,
    ) -> Dict[int, Dict[str, float]]:
        """
        Optimize weights separately for each allergen.

        Args:
            X_val: Validation features
            Y_val: Validation labels

        Returns:
            Dictionary mapping allergen_idx -> {model: weight}
        """
        from sklearn.metrics import f1_score

        # Collect model predictions
        model_predictions = {}
        for name, model in self.models.items():
            if model.is_fitted:
                model_predictions[name] = model.predict_proba(X_val)

        if "rule_prob_limonene" in X_val.columns:
            model_predictions["rule_based"] = self._get_rule_predictions(X_val)

        model_names = list(model_predictions.keys())

        # Optimize for each allergen
        for j in range(self.n_allergens):
            y_true = Y_val[:, j]

            # Skip if only one class
            if len(np.unique(y_true)) < 2:
                self.per_allergen_weights[j] = self.weights.copy()
                continue

            best_weights = self.weights.copy()
            best_score = 0.0

            # Grid search
            weight_options = [0.0, 0.33, 0.67, 1.0]
            from itertools import product as cart_product

            for weight_combo in cart_product(*[weight_options] * len(model_names)):
                total = sum(weight_combo)
                if total == 0:
                    continue

                weights = {
                    name: w / total
                    for name, w in zip(model_names, weight_combo)
                }

                # Compute ensemble for this allergen
                ensemble_proba = np.zeros(len(X_val))
                for name, proba in model_predictions.items():
                    ensemble_proba += weights[name] * proba[:, j]

                y_pred = (ensemble_proba >= 0.5).astype(int)
                score = f1_score(y_true, y_pred, zero_division=0)

                if score > best_score:
                    best_score = score
                    best_weights = weights

            self.per_allergen_weights[j] = best_weights

        return self.per_allergen_weights

    def get_feature_importance(self) -> Dict[str, Dict[str, float]]:
        """
        Get aggregated feature importance from all models.

        Weights importance by model weights.

        Returns:
            Dictionary mapping allergen_name -> {feature_name: importance}
        """
        aggregated = {}

        for name, model in self.models.items():
            if not model.is_fitted:
                continue

            weight = self.weights.get(name, 0.0)
            if weight == 0:
                continue

            model_importance = model.get_feature_importance()

            for allergen_name, features in model_importance.items():
                if allergen_name not in aggregated:
                    aggregated[allergen_name] = {}

                for feature_name, importance in features.items():
                    if feature_name not in aggregated[allergen_name]:
                        aggregated[allergen_name][feature_name] = 0.0

                    aggregated[allergen_name][feature_name] += weight * importance

        return aggregated

    def get_weights(self) -> Dict[str, float]:
        """Get current ensemble weights."""
        return self.weights.copy()

    def set_weights(self, weights: Dict[str, float]) -> None:
        """Set ensemble weights."""
        self.weights = weights
