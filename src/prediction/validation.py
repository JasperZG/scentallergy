"""Validation and evaluation utilities for the prediction system.

Provides tools for:
- Validating predictions against ground truth
- Cross-validation on datasets
- Generating performance reports
- Identifying areas for improvement
"""

import json
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session
from tqdm import tqdm

from src.database.connection import SessionLocal
from src.database.models.allergen import Allergen
from src.database.models.product import Product
from src.database.models.disclosed_allergen import DisclosedAllergen
from src.prediction.rule_engine import RuleBasedPredictor, PredictionResult


@dataclass
class ValidationResult:
    """Results from validating a single prediction."""

    product_id: int
    product_name: str
    brand: str
    true_positives: List[str]
    false_positives: List[str]
    false_negatives: List[str]
    precision: float
    recall: float
    f1_score: float
    threshold: float


@dataclass
class ValidationReport:
    """Comprehensive validation report."""

    evaluation_date: datetime
    model_version: str
    threshold: float
    total_products: int
    overall_precision: float
    overall_recall: float
    overall_f1_score: float
    per_allergen_metrics: Dict[str, Dict[str, float]]
    per_product_results: List[ValidationResult]
    error_analysis: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "evaluation_date": self.evaluation_date.isoformat(),
            "model_version": self.model_version,
            "threshold": self.threshold,
            "summary": {
                "total_products": self.total_products,
                "overall_precision": self.overall_precision,
                "overall_recall": self.overall_recall,
                "overall_f1_score": self.overall_f1_score,
            },
            "per_allergen_metrics": self.per_allergen_metrics,
            "error_analysis": self.error_analysis,
        }

    def save(self, path: Path) -> None:
        """Save report to JSON file."""
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)


class PredictionValidator:
    """
    Validates prediction system against ground truth data.

    Computes standard classification metrics and provides
    detailed error analysis to guide improvements.
    """

    def __init__(self, db: Optional[Session] = None):
        self._external_db = db is not None
        self.db = db or SessionLocal()
        self.predictor = RuleBasedPredictor(self.db)
        self._allergen_cache: Dict[int, Allergen] = {}
        self._load_allergen_cache()

    def _load_allergen_cache(self) -> None:
        """Load allergen ID to object mapping."""
        allergens = self.db.query(Allergen).all()
        for a in allergens:
            self._allergen_cache[a.id] = a

    def validate_single_product(
        self,
        product: Product,
        threshold: float = 0.5,
    ) -> Optional[ValidationResult]:
        """
        Validate prediction for a single product.

        Args:
            product: Product with known disclosures
            threshold: Probability threshold for predictions

        Returns:
            ValidationResult or None if no disclosures available
        """
        # Get actual disclosures
        disclosures = (
            self.db.query(DisclosedAllergen)
            .filter(DisclosedAllergen.product_id == product.id)
            .all()
        )

        if not disclosures:
            return None

        # Get disclosed allergen names
        disclosed_names = set()
        for d in disclosures:
            allergen = self._allergen_cache.get(d.allergen_id)
            if allergen:
                disclosed_names.add(allergen.common_name.lower())

        # Get prediction
        result = self.predictor.predict_from_product(product)

        # Get predicted allergen names above threshold
        predicted_names = set(
            p.allergen_name.lower()
            for p in result.predictions
            if p.probability >= threshold
        )

        # Calculate metrics
        true_positives = predicted_names & disclosed_names
        false_positives = predicted_names - disclosed_names
        false_negatives = disclosed_names - predicted_names

        precision = (
            len(true_positives) / len(predicted_names)
            if predicted_names else 0.0
        )
        recall = (
            len(true_positives) / len(disclosed_names)
            if disclosed_names else 0.0
        )
        f1 = (
            2 * precision * recall / (precision + recall)
            if (precision + recall) > 0 else 0.0
        )

        return ValidationResult(
            product_id=product.id,
            product_name=product.name,
            brand=product.brand,
            true_positives=list(true_positives),
            false_positives=list(false_positives),
            false_negatives=list(false_negatives),
            precision=precision,
            recall=recall,
            f1_score=f1,
            threshold=threshold,
        )

    def validate_dataset(
        self,
        threshold: float = 0.5,
        limit: Optional[int] = None,
        verbose: bool = True,
    ) -> ValidationReport:
        """
        Validate predictor on all products with disclosures.

        Args:
            threshold: Probability threshold for predictions
            limit: Maximum products to evaluate
            verbose: Whether to show progress

        Returns:
            Comprehensive ValidationReport
        """
        # Get products with disclosures
        query = (
            self.db.query(Product)
            .join(DisclosedAllergen)
            .distinct()
        )

        if limit:
            query = query.limit(limit)

        products = query.all()

        # Validate each product
        results = []
        all_true_positives = defaultdict(int)
        all_false_positives = defaultdict(int)
        all_false_negatives = defaultdict(int)

        iterator = tqdm(products, desc="Validating") if verbose else products

        for product in iterator:
            result = self.validate_single_product(product, threshold)
            if result:
                results.append(result)

                # Track per-allergen metrics
                for tp in result.true_positives:
                    all_true_positives[tp] += 1
                for fp in result.false_positives:
                    all_false_positives[fp] += 1
                for fn in result.false_negatives:
                    all_false_negatives[fn] += 1

        # Calculate overall metrics
        total_tp = sum(all_true_positives.values())
        total_fp = sum(all_false_positives.values())
        total_fn = sum(all_false_negatives.values())

        overall_precision = (
            total_tp / (total_tp + total_fp)
            if (total_tp + total_fp) > 0 else 0.0
        )
        overall_recall = (
            total_tp / (total_tp + total_fn)
            if (total_tp + total_fn) > 0 else 0.0
        )
        overall_f1 = (
            2 * overall_precision * overall_recall / (overall_precision + overall_recall)
            if (overall_precision + overall_recall) > 0 else 0.0
        )

        # Calculate per-allergen metrics
        per_allergen_metrics = {}
        all_allergens = (
            set(all_true_positives.keys()) |
            set(all_false_positives.keys()) |
            set(all_false_negatives.keys())
        )

        for allergen in all_allergens:
            tp = all_true_positives[allergen]
            fp = all_false_positives[allergen]
            fn = all_false_negatives[allergen]

            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = (
                2 * precision * recall / (precision + recall)
                if (precision + recall) > 0 else 0.0
            )

            per_allergen_metrics[allergen] = {
                "precision": round(precision, 3),
                "recall": round(recall, 3),
                "f1_score": round(f1, 3),
                "true_positives": tp,
                "false_positives": fp,
                "false_negatives": fn,
            }

        # Generate error analysis
        error_analysis = self._analyze_errors(results)

        return ValidationReport(
            evaluation_date=datetime.now(),
            model_version="rule_based_v1",
            threshold=threshold,
            total_products=len(results),
            overall_precision=round(overall_precision, 3),
            overall_recall=round(overall_recall, 3),
            overall_f1_score=round(overall_f1, 3),
            per_allergen_metrics=per_allergen_metrics,
            per_product_results=results,
            error_analysis=error_analysis,
        )

    def _analyze_errors(
        self,
        results: List[ValidationResult],
    ) -> Dict[str, Any]:
        """Analyze patterns in prediction errors."""
        # Count error types
        fp_counter = defaultdict(int)
        fn_counter = defaultdict(int)

        for result in results:
            for fp in result.false_positives:
                fp_counter[fp] += 1
            for fn in result.false_negatives:
                fn_counter[fn] += 1

        # Most common false positives (over-predicted)
        top_fp = sorted(
            fp_counter.items(),
            key=lambda x: x[1],
            reverse=True,
        )[:10]

        # Most common false negatives (under-predicted)
        top_fn = sorted(
            fn_counter.items(),
            key=lambda x: x[1],
            reverse=True,
        )[:10]

        # Products with worst performance
        worst_products = sorted(
            results,
            key=lambda x: x.f1_score,
        )[:10]

        return {
            "most_over_predicted": [
                {"allergen": a, "count": c} for a, c in top_fp
            ],
            "most_under_predicted": [
                {"allergen": a, "count": c} for a, c in top_fn
            ],
            "worst_performing_products": [
                {
                    "product_id": p.product_id,
                    "product_name": p.product_name,
                    "f1_score": p.f1_score,
                    "false_positives": p.false_positives,
                    "false_negatives": p.false_negatives,
                }
                for p in worst_products
            ],
            "recommendations": self._generate_recommendations(top_fp, top_fn),
        }

    def _generate_recommendations(
        self,
        top_fp: List[Tuple[str, int]],
        top_fn: List[Tuple[str, int]],
    ) -> List[str]:
        """Generate recommendations based on error patterns."""
        recommendations = []

        # Check for over-prediction issues
        if top_fp:
            allergen, count = top_fp[0]
            recommendations.append(
                f"Consider lowering base probability for '{allergen}' - "
                f"over-predicted {count} times"
            )

        # Check for under-prediction issues
        if top_fn:
            allergen, count = top_fn[0]
            recommendations.append(
                f"Add more rules for '{allergen}' - "
                f"under-predicted {count} times"
            )

        # Check for high false positive rate
        total_fp = sum(c for _, c in top_fp)
        total_fn = sum(c for _, c in top_fn)

        if total_fp > total_fn * 2:
            recommendations.append(
                "Overall tendency to over-predict - consider raising threshold or "
                "lowering base probabilities"
            )
        elif total_fn > total_fp * 2:
            recommendations.append(
                "Overall tendency to under-predict - consider lowering threshold or "
                "adding more rules"
            )

        return recommendations

    def threshold_analysis(
        self,
        thresholds: List[float] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Analyze performance at different thresholds.

        Generates predictions once, then re-evaluates at each threshold
        to avoid redundant computation.

        Args:
            thresholds: List of thresholds to test
            limit: Maximum products to evaluate

        Returns:
            List of metrics for each threshold
        """
        if thresholds is None:
            thresholds = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]

        # Get products with disclosures (once)
        query = (
            self.db.query(Product)
            .join(DisclosedAllergen)
            .distinct()
        )
        if limit:
            query = query.limit(limit)
        products = query.all()

        # Pre-compute predictions and disclosed sets for each product
        cached = []
        for product in products:
            disclosures = (
                self.db.query(DisclosedAllergen)
                .filter(DisclosedAllergen.product_id == product.id)
                .all()
            )
            if not disclosures:
                continue

            disclosed_names = set()
            for d in disclosures:
                allergen = self._allergen_cache.get(d.allergen_id)
                if allergen:
                    disclosed_names.add(allergen.common_name.lower())

            prediction_result = self.predictor.predict_from_product(product)
            cached.append((disclosed_names, prediction_result))

        # Evaluate each threshold against cached predictions
        results = []
        for threshold in thresholds:
            total_tp = 0
            total_fp = 0
            total_fn = 0

            for disclosed_names, prediction_result in cached:
                predicted_names = set(
                    p.allergen_name.lower()
                    for p in prediction_result.predictions
                    if p.probability >= threshold
                )
                total_tp += len(predicted_names & disclosed_names)
                total_fp += len(predicted_names - disclosed_names)
                total_fn += len(disclosed_names - predicted_names)

            precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
            recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
            f1 = (
                2 * precision * recall / (precision + recall)
                if (precision + recall) > 0 else 0.0
            )

            results.append({
                "threshold": threshold,
                "precision": round(precision, 3),
                "recall": round(recall, 3),
                "f1_score": round(f1, 3),
            })

        return results

    def find_optimal_threshold(
        self,
        metric: str = "f1_score",
        limit: Optional[int] = None,
    ) -> Tuple[float, Dict[str, float]]:
        """
        Find optimal threshold for a given metric.

        Args:
            metric: Metric to optimize ("precision", "recall", or "f1_score")
            limit: Maximum products to evaluate

        Returns:
            Tuple of (optimal_threshold, metrics_at_threshold)
        """
        thresholds = [0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8]
        results = self.threshold_analysis(thresholds, limit)

        best = max(results, key=lambda x: x[metric])
        return best["threshold"], {
            "precision": best["precision"],
            "recall": best["recall"],
            "f1_score": best["f1_score"],
        }

    def cross_validate(
        self,
        n_folds: int = 5,
        threshold: float = 0.5,
    ) -> Dict[str, Any]:
        """
        Perform k-fold cross-validation.

        Note: This is a simplified version that randomly splits products.
        For proper temporal validation, use temporal_cross_validate.

        Args:
            n_folds: Number of folds
            threshold: Probability threshold

        Returns:
            Cross-validation results
        """
        # Get all products with disclosures
        products = (
            self.db.query(Product)
            .join(DisclosedAllergen)
            .distinct()
            .all()
        )

        if len(products) < n_folds:
            return {
                "error": f"Not enough products ({len(products)}) for {n_folds}-fold CV"
            }

        # Split into folds
        import random
        random.shuffle(products)
        fold_size = len(products) // n_folds
        folds = []
        for i in range(n_folds):
            start = i * fold_size
            end = start + fold_size if i < n_folds - 1 else len(products)
            folds.append(products[start:end])

        # Evaluate each fold
        fold_metrics = []
        for i, fold in enumerate(folds):
            fold_results = []
            for product in fold:
                result = self.validate_single_product(product, threshold)
                if result:
                    fold_results.append(result)

            if fold_results:
                avg_precision = sum(r.precision for r in fold_results) / len(fold_results)
                avg_recall = sum(r.recall for r in fold_results) / len(fold_results)
                avg_f1 = sum(r.f1_score for r in fold_results) / len(fold_results)

                fold_metrics.append({
                    "fold": i + 1,
                    "products": len(fold_results),
                    "precision": round(avg_precision, 3),
                    "recall": round(avg_recall, 3),
                    "f1_score": round(avg_f1, 3),
                })

        # Calculate overall statistics
        if fold_metrics:
            avg_precision = sum(f["precision"] for f in fold_metrics) / len(fold_metrics)
            avg_recall = sum(f["recall"] for f in fold_metrics) / len(fold_metrics)
            avg_f1 = sum(f["f1_score"] for f in fold_metrics) / len(fold_metrics)

            # Calculate standard deviations
            import statistics
            std_precision = statistics.stdev([f["precision"] for f in fold_metrics])
            std_recall = statistics.stdev([f["recall"] for f in fold_metrics])
            std_f1 = statistics.stdev([f["f1_score"] for f in fold_metrics])

            return {
                "n_folds": n_folds,
                "threshold": threshold,
                "total_products": len(products),
                "mean_precision": round(avg_precision, 3),
                "mean_recall": round(avg_recall, 3),
                "mean_f1_score": round(avg_f1, 3),
                "std_precision": round(std_precision, 3),
                "std_recall": round(std_recall, 3),
                "std_f1_score": round(std_f1, 3),
                "fold_results": fold_metrics,
            }

        return {"error": "No valid results from cross-validation"}

    def close(self) -> None:
        """Close database connection if we created it."""
        if not self._external_db:
            self.db.close()


def run_validation(
    threshold: float = 0.5,
    limit: Optional[int] = None,
    output_path: Optional[Path] = None,
) -> ValidationReport:
    """
    Run full validation and optionally save report.

    Args:
        threshold: Probability threshold
        limit: Maximum products to evaluate
        output_path: Optional path to save report

    Returns:
        ValidationReport
    """
    validator = PredictionValidator()

    try:
        report = validator.validate_dataset(threshold=threshold, limit=limit)

        if output_path:
            report.save(output_path)
            print(f"Report saved to {output_path}")

        return report
    finally:
        validator.close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Validate allergen predictions")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    output = Path(args.output) if args.output else None
    report = run_validation(
        threshold=args.threshold,
        limit=args.limit,
        output_path=output,
    )

    print("\n=== Validation Report ===")
    print(f"Products evaluated: {report.total_products}")
    print(f"Overall Precision: {report.overall_precision:.1%}")
    print(f"Overall Recall: {report.overall_recall:.1%}")
    print(f"Overall F1 Score: {report.overall_f1_score:.1%}")

    if report.error_analysis.get("recommendations"):
        print("\nRecommendations:")
        for rec in report.error_analysis["recommendations"]:
            print(f"  - {rec}")
