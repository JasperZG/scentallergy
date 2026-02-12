"""SHAP-based explanations for ML predictions."""

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False

from src.ml.models.base import BaseAllergenModel


class AllergenExplainer:
    """
    Generate SHAP-based explanations for allergen predictions.

    Uses TreeExplainer for tree-based models (RF, XGBoost)
    and DeepExplainer for neural networks.
    """

    def __init__(self, model: BaseAllergenModel, feature_names: List[str]):
        """
        Initialize explainer.

        Args:
            model: Trained allergen model
            feature_names: List of feature names
        """
        if not HAS_SHAP:
            raise ImportError("SHAP is required. Install with: pip install shap")

        self.model = model
        self.feature_names = feature_names
        self.explainers: Dict[int, Any] = {}

        self._setup_explainers()

    def _setup_explainers(self) -> None:
        """Set up SHAP explainers for the model."""
        from src.ml.models.random_forest import RandomForestAllergenModel
        from src.ml.models.xgboost_model import XGBoostAllergenModel

        if isinstance(self.model, (RandomForestAllergenModel, XGBoostAllergenModel)):
            # TreeExplainer for each allergen
            models = self.model.get_models()
            for j, sklearn_model in models.items():
                try:
                    self.explainers[j] = shap.TreeExplainer(sklearn_model)
                except Exception:
                    pass

    def explain_prediction(
        self,
        X: pd.DataFrame,
        allergen_idx: int,
        top_n: int = 10,
    ) -> Dict[str, Any]:
        """
        Explain prediction for a specific allergen.

        Args:
            X: Feature DataFrame (single sample)
            allergen_idx: Index of allergen (0-25)
            top_n: Number of top features to return

        Returns:
            Dictionary with explanation
        """
        if allergen_idx not in self.explainers:
            return {
                "allergen_idx": allergen_idx,
                "allergen_name": BaseAllergenModel.ALLERGEN_NAMES[allergen_idx],
                "error": "No explainer available for this allergen",
            }

        explainer = self.explainers[allergen_idx]
        shap_values = explainer.shap_values(X)

        # Handle different SHAP output formats
        if isinstance(shap_values, list):
            # For binary classification, take class 1
            values = shap_values[1] if len(shap_values) > 1 else shap_values[0]
        else:
            values = shap_values

        values = values.flatten()

        # Get top positive and negative contributions
        feature_contributions = list(zip(self.feature_names, values))
        feature_contributions.sort(key=lambda x: x[1], reverse=True)

        top_positive = [
            {"feature": name, "contribution": float(val)}
            for name, val in feature_contributions[:top_n]
            if val > 0
        ]

        feature_contributions.sort(key=lambda x: x[1])
        top_negative = [
            {"feature": name, "contribution": float(val)}
            for name, val in feature_contributions[:top_n]
            if val < 0
        ]

        # Base value (expected value)
        base_value = float(explainer.expected_value)
        if isinstance(explainer.expected_value, np.ndarray):
            base_value = float(explainer.expected_value[1] if len(explainer.expected_value) > 1 else explainer.expected_value[0])

        return {
            "allergen_idx": allergen_idx,
            "allergen_name": BaseAllergenModel.ALLERGEN_NAMES[allergen_idx],
            "base_value": base_value,
            "top_positive_features": top_positive,
            "top_negative_features": top_negative,
            "total_shap_sum": float(values.sum()),
        }

    def explain_all_allergens(
        self,
        X: pd.DataFrame,
        top_n: int = 5,
    ) -> List[Dict[str, Any]]:
        """
        Explain predictions for all allergens.

        Args:
            X: Feature DataFrame (single sample)
            top_n: Number of top features per allergen

        Returns:
            List of explanations for each allergen
        """
        explanations = []

        for j in range(len(BaseAllergenModel.ALLERGEN_NAMES)):
            explanation = self.explain_prediction(X, j, top_n)
            explanations.append(explanation)

        return explanations

    def get_global_feature_importance(
        self,
        X: pd.DataFrame,
        allergen_idx: int,
    ) -> Dict[str, float]:
        """
        Get global feature importance using SHAP values.

        Args:
            X: Feature DataFrame (multiple samples)
            allergen_idx: Index of allergen

        Returns:
            Dictionary of feature_name -> mean absolute SHAP value
        """
        if allergen_idx not in self.explainers:
            return {}

        explainer = self.explainers[allergen_idx]
        shap_values = explainer.shap_values(X)

        if isinstance(shap_values, list):
            values = shap_values[1] if len(shap_values) > 1 else shap_values[0]
        else:
            values = shap_values

        # Mean absolute SHAP value per feature
        mean_abs_shap = np.abs(values).mean(axis=0)

        return dict(zip(self.feature_names, mean_abs_shap))

    def generate_explanation_text(
        self,
        explanation: Dict[str, Any],
        probability: float,
    ) -> str:
        """
        Generate human-readable explanation text.

        Args:
            explanation: SHAP explanation dict
            probability: Predicted probability

        Returns:
            Formatted explanation text
        """
        lines = [
            f"Explanation for {explanation['allergen_name']}",
            f"Predicted probability: {probability:.1%}",
            "",
        ]

        if "error" in explanation:
            lines.append(f"Note: {explanation['error']}")
            return "\n".join(lines)

        lines.append("Top factors INCREASING probability:")
        for item in explanation.get("top_positive_features", [])[:5]:
            lines.append(f"  + {item['feature']}: {item['contribution']:+.3f}")

        lines.append("")
        lines.append("Top factors DECREASING probability:")
        for item in explanation.get("top_negative_features", [])[:5]:
            lines.append(f"  - {item['feature']}: {item['contribution']:+.3f}")

        return "\n".join(lines)


def create_feature_importance_json(
    explanations: List[Dict[str, Any]],
    probabilities: np.ndarray,
) -> Dict[str, Any]:
    """
    Create JSON-serializable feature importance for database storage.

    Args:
        explanations: List of SHAP explanations
        probabilities: Array of predicted probabilities

    Returns:
        JSON-compatible dictionary
    """
    result = {}

    for explanation, prob in zip(explanations, probabilities):
        allergen_name = explanation.get("allergen_name", "unknown")

        result[allergen_name] = {
            "probability": float(prob),
            "base_value": explanation.get("base_value", 0.5),
            "top_positive": explanation.get("top_positive_features", [])[:5],
            "top_negative": explanation.get("top_negative_features", [])[:5],
        }

    return result
