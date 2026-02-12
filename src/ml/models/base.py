"""Base class for allergen prediction models."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd


class BaseAllergenModel(ABC):
    """
    Abstract base class for allergen prediction models.

    All models predict probabilities for 26 EU-regulated allergens.
    """

    # The 26 EU allergen names
    ALLERGEN_NAMES = [
        "Amyl cinnamal",
        "Benzyl alcohol",
        "Cinnamyl alcohol",
        "Citral",
        "Eugenol",
        "Hydroxycitronellal",
        "Isoeugenol",
        "Amylcinnamyl alcohol",
        "Benzyl salicylate",
        "Cinnamal",
        "Coumarin",
        "Geraniol",
        "HICC",
        "Anise alcohol",
        "Benzyl cinnamate",
        "Farnesol",
        "Lilial",
        "Linalool",
        "Benzyl benzoate",
        "Citronellol",
        "Hexyl cinnamal",
        "Limonene",
        "Methyl 2-octynoate",
        "Alpha-isomethyl ionone",
        "Oakmoss extract",
        "Treemoss extract",
    ]

    def __init__(self, name: str):
        """
        Initialize base model.

        Args:
            name: Model identifier (e.g., 'random_forest', 'xgboost')
        """
        self.name = name
        self._is_fitted = False
        self._feature_names: List[str] = []

    @property
    def n_allergens(self) -> int:
        """Number of allergens to predict."""
        return len(self.ALLERGEN_NAMES)

    @property
    def is_fitted(self) -> bool:
        """Check if model has been fitted."""
        return self._is_fitted

    @abstractmethod
    def fit(
        self,
        X_train: pd.DataFrame,
        Y_train: np.ndarray,
        X_val: Optional[pd.DataFrame] = None,
        Y_val: Optional[np.ndarray] = None,
        class_weights: Optional[Dict[int, Dict[int, float]]] = None,
    ) -> "BaseAllergenModel":
        """
        Fit the model on training data.

        Args:
            X_train: Training features (n_samples, n_features)
            Y_train: Training labels (n_samples, 26)
            X_val: Optional validation features
            Y_val: Optional validation labels
            class_weights: Optional per-allergen class weights

        Returns:
            self for chaining
        """
        pass

    @abstractmethod
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """
        Predict probabilities for all allergens.

        Args:
            X: Features (n_samples, n_features)

        Returns:
            Probabilities (n_samples, 26) in range [0, 1]
        """
        pass

    def predict(self, X: pd.DataFrame, threshold: float = 0.5) -> np.ndarray:
        """
        Predict binary labels for all allergens.

        Args:
            X: Features (n_samples, n_features)
            threshold: Classification threshold

        Returns:
            Binary predictions (n_samples, 26)
        """
        proba = self.predict_proba(X)
        return (proba >= threshold).astype(int)

    @abstractmethod
    def get_feature_importance(self) -> Dict[str, Dict[str, float]]:
        """
        Get feature importance for each allergen.

        Returns:
            Dictionary mapping allergen_name -> {feature_name: importance}
        """
        pass

    def get_top_features(
        self, allergen_idx: int, top_n: int = 10
    ) -> List[tuple]:
        """
        Get top N most important features for an allergen.

        Args:
            allergen_idx: Index of allergen (0-25)
            top_n: Number of features to return

        Returns:
            List of (feature_name, importance) tuples sorted by importance
        """
        importance = self.get_feature_importance()
        allergen_name = self.ALLERGEN_NAMES[allergen_idx]

        if allergen_name not in importance:
            return []

        features = importance[allergen_name]
        sorted_features = sorted(features.items(), key=lambda x: abs(x[1]), reverse=True)
        return sorted_features[:top_n]

    def evaluate(
        self, X: pd.DataFrame, Y: np.ndarray, threshold: float = 0.5
    ) -> Dict[str, Any]:
        """
        Evaluate model on test data.

        Args:
            X: Features
            Y: True labels
            threshold: Classification threshold

        Returns:
            Dictionary of evaluation metrics
        """
        from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score

        Y_proba = self.predict_proba(X)
        Y_pred = (Y_proba >= threshold).astype(int)

        metrics = {
            "per_allergen": {},
            "macro_precision": 0.0,
            "macro_recall": 0.0,
            "macro_f1": 0.0,
        }

        precisions = []
        recalls = []
        f1s = []
        aucs = []

        for j, allergen_name in enumerate(self.ALLERGEN_NAMES):
            y_true = Y[:, j]
            y_pred = Y_pred[:, j]
            y_proba = Y_proba[:, j]

            # Skip if only one class present
            if len(np.unique(y_true)) < 2:
                continue

            precision = precision_score(y_true, y_pred, zero_division=0)
            recall = recall_score(y_true, y_pred, zero_division=0)
            f1 = f1_score(y_true, y_pred, zero_division=0)

            try:
                auc = roc_auc_score(y_true, y_proba)
            except ValueError:
                auc = 0.5

            metrics["per_allergen"][allergen_name] = {
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "auc": auc,
                "support": int(y_true.sum()),
            }

            precisions.append(precision)
            recalls.append(recall)
            f1s.append(f1)
            aucs.append(auc)

        # Macro averages
        if precisions:
            metrics["macro_precision"] = np.mean(precisions)
            metrics["macro_recall"] = np.mean(recalls)
            metrics["macro_f1"] = np.mean(f1s)
            metrics["macro_auc"] = np.mean(aucs)

        return metrics
