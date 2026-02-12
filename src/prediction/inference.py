"""High-level allergen inference interface.

Provides a simplified API for making allergen predictions
with automatic database session management.
"""

from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Generator

from sqlalchemy.orm import Session

from src.database.connection import SessionLocal
from src.database.models.product import Product
from src.database.models.disclosed_allergen import DisclosedAllergen
from src.prediction.rule_engine import RuleBasedPredictor, PredictionResult


class AllergenInference:
    """
    High-level interface for allergen predictions.

    Example usage:
        inference = AllergenInference()

        # Predict from product attributes
        result = inference.predict_from_notes(
            product_name="Sauvage",
            brand="Dior",
            notes=["bergamot", "lavender", "ambroxan"],
            scent_family="aromatic",
            release_year=2015,
        )

        # Get high-risk allergens
        high_risk = inference.get_high_risk_allergens(result)

        # Validate against known disclosures
        metrics = inference.validate_prediction(result, disclosed_list)
    """

    def __init__(self, db: Optional[Session] = None):
        """
        Initialize inference engine.

        Args:
            db: Optional database session (creates one if not provided)
        """
        self._external_db = db is not None
        self.db = db or SessionLocal()
        self.predictor = RuleBasedPredictor(self.db)

    def predict_from_notes(
        self,
        product_name: str,
        brand: str,
        notes: List[str],
        scent_family: Optional[str] = None,
        concentration_type: Optional[str] = None,
        release_year: Optional[int] = None,
    ) -> PredictionResult:
        """
        Make allergen predictions from product attributes.

        Args:
            product_name: Name of the fragrance
            brand: Brand name
            notes: List of scent notes (top, heart, base combined)
            scent_family: Optional scent family category
            concentration_type: Optional concentration type (EDP, EDT, etc.)
            release_year: Optional release year for temporal context

        Returns:
            PredictionResult with all predictions
        """
        return self.predictor.predict(
            product_name=product_name,
            brand=brand,
            notes=notes,
            scent_family=scent_family,
            concentration_type=concentration_type,
            release_year=release_year,
        )

    def predict_from_product_id(self, product_id: int) -> Optional[PredictionResult]:
        """
        Make predictions for a product in the database.

        Args:
            product_id: Database ID of the product

        Returns:
            PredictionResult or None if product not found
        """
        product = self.db.query(Product).get(product_id)
        if not product:
            return None

        return self.predictor.predict_from_product(product)

    def predict_batch(
        self,
        product_ids: List[int],
    ) -> List[PredictionResult]:
        """
        Make predictions for multiple products.

        Args:
            product_ids: List of product database IDs

        Returns:
            List of PredictionResults (skips products not found)
        """
        results = []
        for product_id in product_ids:
            result = self.predict_from_product_id(product_id)
            if result:
                results.append(result)
        return results

    def get_high_risk_allergens(
        self,
        result: PredictionResult,
        threshold: float = 0.7,
    ) -> List[Dict[str, Any]]:
        """
        Get allergens with high probability of presence.

        Args:
            result: PredictionResult from a prediction
            threshold: Minimum probability to be considered high risk

        Returns:
            List of high-risk allergen info
        """
        high_risk = []
        for pred in result.predictions:
            if pred.probability >= threshold:
                high_risk.append({
                    "allergen_name": pred.allergen_name,
                    "inci_name": pred.inci_name,
                    "probability": pred.probability,
                    "confidence": pred.confidence_level,
                    "main_notes": pred.contributing_notes[:3],
                })
        return high_risk

    def get_allergen_warnings(
        self,
        result: PredictionResult,
        user_allergens: List[str],
    ) -> List[Dict[str, Any]]:
        """
        Get warnings for allergens a specific user is sensitive to.

        Args:
            result: PredictionResult from a prediction
            user_allergens: List of allergen names the user is sensitive to

        Returns:
            List of relevant warnings
        """
        user_allergen_set = set(a.lower() for a in user_allergens)
        warnings = []

        for pred in result.predictions:
            allergen_lower = pred.allergen_name.lower()
            inci_lower = pred.inci_name.lower()

            if allergen_lower in user_allergen_set or inci_lower in user_allergen_set:
                severity = "high" if pred.probability >= 0.7 else (
                    "medium" if pred.probability >= 0.4 else "low"
                )
                warnings.append({
                    "allergen": pred.allergen_name,
                    "probability": pred.probability,
                    "severity": severity,
                    "reasoning": pred.reasoning[0] if pred.reasoning else None,
                    "recommendation": self._get_recommendation(pred.probability),
                })

        # Sort by probability descending
        warnings.sort(key=lambda x: x["probability"], reverse=True)
        return warnings

    def _get_recommendation(self, probability: float) -> str:
        """Get recommendation based on probability."""
        if probability >= 0.8:
            return "Strongly recommend avoiding this product"
        elif probability >= 0.6:
            return "Consider patch testing before use"
        elif probability >= 0.4:
            return "Moderate risk - use with caution"
        else:
            return "Low risk, but monitor for reactions"

    def validate_prediction(
        self,
        result: PredictionResult,
        disclosed_allergens: List[str],
        threshold: float = 0.5,
    ) -> Dict[str, Any]:
        """
        Validate predictions against actual disclosed allergens.

        Args:
            result: PredictionResult to validate
            disclosed_allergens: List of actually disclosed allergen names
            threshold: Probability threshold for positive predictions

        Returns:
            Validation metrics (precision, recall, F1, etc.)
        """
        return self.predictor.validate_against_disclosed(
            predictions=result.predictions,
            disclosed_allergens=disclosed_allergens,
            threshold=threshold,
        )

    def evaluate_on_dataset(
        self,
        threshold: float = 0.5,
        limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Evaluate predictor on products with known disclosures.

        Args:
            threshold: Probability threshold for predictions
            limit: Maximum number of products to evaluate

        Returns:
            Aggregate evaluation metrics
        """
        # Get products that have disclosed allergens
        query = (
            self.db.query(Product)
            .join(DisclosedAllergen)
            .distinct()
        )

        if limit:
            query = query.limit(limit)

        products = query.all()

        if not products:
            return {
                "error": "No products with disclosed allergens found",
                "products_evaluated": 0,
            }

        # Aggregate metrics
        all_true_positives = 0
        all_false_positives = 0
        all_false_negatives = 0
        product_metrics = []

        for product in products:
            # Get prediction
            result = self.predictor.predict_from_product(product)

            # Get actual disclosed allergens for this product
            disclosures = (
                self.db.query(DisclosedAllergen)
                .filter(DisclosedAllergen.product_id == product.id)
                .all()
            )

            disclosed_names = []
            for d in disclosures:
                if d.allergen:
                    disclosed_names.append(d.allergen.common_name)

            if not disclosed_names:
                continue

            # Validate
            metrics = self.predictor.validate_against_disclosed(
                predictions=result.predictions,
                disclosed_allergens=disclosed_names,
                threshold=threshold,
            )

            all_true_positives += len(metrics["true_positives"])
            all_false_positives += len(metrics["false_positives"])
            all_false_negatives += len(metrics["false_negatives"])

            product_metrics.append({
                "product_id": product.id,
                "product_name": product.name,
                "precision": metrics["precision"],
                "recall": metrics["recall"],
                "f1_score": metrics["f1_score"],
            })

        # Calculate overall metrics
        total_predicted = all_true_positives + all_false_positives
        total_actual = all_true_positives + all_false_negatives

        overall_precision = (
            all_true_positives / total_predicted if total_predicted > 0 else 0.0
        )
        overall_recall = (
            all_true_positives / total_actual if total_actual > 0 else 0.0
        )
        overall_f1 = (
            2 * overall_precision * overall_recall / (overall_precision + overall_recall)
            if (overall_precision + overall_recall) > 0 else 0.0
        )

        return {
            "threshold": threshold,
            "products_evaluated": len(product_metrics),
            "overall_precision": round(overall_precision, 3),
            "overall_recall": round(overall_recall, 3),
            "overall_f1_score": round(overall_f1, 3),
            "true_positives": all_true_positives,
            "false_positives": all_false_positives,
            "false_negatives": all_false_negatives,
            "per_product_metrics": product_metrics,
        }

    def compare_thresholds(
        self,
        result: PredictionResult,
        disclosed_allergens: List[str],
        thresholds: List[float] = None,
    ) -> List[Dict[str, Any]]:
        """
        Compare prediction accuracy at different thresholds.

        Args:
            result: PredictionResult to validate
            disclosed_allergens: List of actually disclosed allergen names
            thresholds: List of thresholds to test

        Returns:
            List of metrics for each threshold
        """
        if thresholds is None:
            thresholds = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8]

        results = []
        for threshold in thresholds:
            metrics = self.validate_prediction(result, disclosed_allergens, threshold)
            results.append(metrics)

        return results

    def explain_prediction(
        self,
        result: PredictionResult,
        allergen_name: str,
    ) -> Optional[Dict[str, Any]]:
        """
        Get detailed explanation for a specific allergen prediction.

        Args:
            result: PredictionResult containing predictions
            allergen_name: Name of allergen to explain

        Returns:
            Detailed explanation or None if allergen not in predictions
        """
        allergen_lower = allergen_name.lower()

        for pred in result.predictions:
            if (pred.allergen_name.lower() == allergen_lower or
                pred.inci_name.lower() == allergen_lower):
                return {
                    "allergen_name": pred.allergen_name,
                    "inci_name": pred.inci_name,
                    "probability": pred.probability,
                    "confidence_level": pred.confidence_level,
                    "explanation": {
                        "contributing_notes": pred.contributing_notes,
                        "reasoning_chain": pred.reasoning,
                        "evidence_sources": pred.evidence_sources,
                    },
                    "interpretation": self._interpret_probability(pred.probability),
                }

        return None

    def _interpret_probability(self, probability: float) -> str:
        """Provide human-readable interpretation of probability."""
        if probability >= 0.9:
            return "Almost certainly contains this allergen"
        elif probability >= 0.75:
            return "Very likely contains this allergen"
        elif probability >= 0.6:
            return "Likely contains this allergen"
        elif probability >= 0.4:
            return "May contain this allergen"
        elif probability >= 0.2:
            return "Possibly contains this allergen at low levels"
        else:
            return "Unlikely to contain this allergen"

    def close(self) -> None:
        """Close database connection if we created it."""
        if not self._external_db:
            self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False


@contextmanager
def allergen_inference() -> Generator[AllergenInference, None, None]:
    """Context manager for allergen inference with automatic cleanup."""
    inference = AllergenInference()
    try:
        yield inference
    finally:
        inference.close()


def quick_predict(
    product_name: str,
    brand: str,
    notes: List[str],
    scent_family: Optional[str] = None,
    concentration_type: Optional[str] = None,
    release_year: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Quick prediction function for one-off predictions.

    Example:
        result = quick_predict(
            product_name="Aventus",
            brand="Creed",
            notes=["pineapple", "bergamot", "blackcurrant", "birch", "musk"],
            scent_family="woody",
            release_year=2010,
        )

    Returns:
        Dictionary with predictions and summary
    """
    with allergen_inference() as inference:
        result = inference.predict_from_notes(
            product_name=product_name,
            brand=brand,
            notes=notes,
            scent_family=scent_family,
            concentration_type=concentration_type,
            release_year=release_year,
        )
        return result.to_dict()
