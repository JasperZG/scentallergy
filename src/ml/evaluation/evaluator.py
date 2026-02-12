"""Comprehensive model evaluation for ML pipeline."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    precision_recall_curve,
    average_precision_score,
)

from src.ml.models.base import BaseAllergenModel


@dataclass
class AllergenMetrics:
    """Metrics for a single allergen."""
    name: str
    precision: float
    recall: float
    f1: float
    auc_roc: float
    average_precision: float
    support: int
    threshold: float = 0.5


@dataclass
class EvaluationReport:
    """Complete evaluation report."""
    model_name: str
    model_version: str
    evaluation_date: datetime
    threshold: float

    # Aggregate metrics
    macro_precision: float
    macro_recall: float
    macro_f1: float
    macro_auc: float

    micro_precision: float
    micro_recall: float
    micro_f1: float

    # Per-allergen metrics
    per_allergen: Dict[str, AllergenMetrics] = field(default_factory=dict)

    # Additional analysis
    best_allergens: List[str] = field(default_factory=list)
    worst_allergens: List[str] = field(default_factory=list)


class MLEvaluator:
    """
    Comprehensive evaluation for allergen prediction models.

    Computes per-allergen and aggregate metrics, threshold analysis,
    and model comparison.
    """

    ALLERGEN_NAMES = BaseAllergenModel.ALLERGEN_NAMES

    def __init__(self, default_threshold: float = 0.5):
        """
        Initialize evaluator.

        Args:
            default_threshold: Default classification threshold
        """
        self.default_threshold = default_threshold

    def evaluate_model(
        self,
        model: BaseAllergenModel,
        X: pd.DataFrame,
        Y: np.ndarray,
        threshold: Optional[float] = None,
        model_version: str = "unknown",
    ) -> EvaluationReport:
        """
        Evaluate a model on test data.

        Args:
            model: Trained model
            X: Test features
            Y: True labels
            threshold: Classification threshold
            model_version: Model version string

        Returns:
            Complete evaluation report
        """
        threshold = threshold or self.default_threshold
        Y_proba = model.predict_proba(X)
        Y_pred = (Y_proba >= threshold).astype(int)

        # Compute metrics
        per_allergen = {}
        precisions, recalls, f1s, aucs = [], [], [], []

        for j, allergen_name in enumerate(self.ALLERGEN_NAMES):
            y_true = Y[:, j]
            y_pred = Y_pred[:, j]
            y_proba = Y_proba[:, j]

            support = int(y_true.sum())

            # Skip if only one class
            if len(np.unique(y_true)) < 2:
                continue

            precision = precision_score(y_true, y_pred, zero_division=0)
            recall = recall_score(y_true, y_pred, zero_division=0)
            f1 = f1_score(y_true, y_pred, zero_division=0)

            try:
                auc = roc_auc_score(y_true, y_proba)
                avg_precision = average_precision_score(y_true, y_proba)
            except ValueError:
                auc = 0.5
                avg_precision = 0.0

            metrics = AllergenMetrics(
                name=allergen_name,
                precision=precision,
                recall=recall,
                f1=f1,
                auc_roc=auc,
                average_precision=avg_precision,
                support=support,
                threshold=threshold,
            )
            per_allergen[allergen_name] = metrics

            precisions.append(precision)
            recalls.append(recall)
            f1s.append(f1)
            aucs.append(auc)

        # Aggregate metrics
        macro_precision = np.mean(precisions) if precisions else 0.0
        macro_recall = np.mean(recalls) if recalls else 0.0
        macro_f1 = np.mean(f1s) if f1s else 0.0
        macro_auc = np.mean(aucs) if aucs else 0.5

        # Micro-averaged
        Y_flat = Y.flatten()
        Y_pred_flat = Y_pred.flatten()
        micro_precision = precision_score(Y_flat, Y_pred_flat, zero_division=0)
        micro_recall = recall_score(Y_flat, Y_pred_flat, zero_division=0)
        micro_f1 = f1_score(Y_flat, Y_pred_flat, zero_division=0)

        # Find best/worst allergens
        allergen_f1s = [(name, m.f1) for name, m in per_allergen.items()]
        allergen_f1s.sort(key=lambda x: x[1], reverse=True)

        best_allergens = [name for name, _ in allergen_f1s[:5]]
        worst_allergens = [name for name, _ in allergen_f1s[-5:]]

        return EvaluationReport(
            model_name=model.name,
            model_version=model_version,
            evaluation_date=datetime.now(),
            threshold=threshold,
            macro_precision=macro_precision,
            macro_recall=macro_recall,
            macro_f1=macro_f1,
            macro_auc=macro_auc,
            micro_precision=micro_precision,
            micro_recall=micro_recall,
            micro_f1=micro_f1,
            per_allergen=per_allergen,
            best_allergens=best_allergens,
            worst_allergens=worst_allergens,
        )

    def threshold_analysis(
        self,
        model: BaseAllergenModel,
        X: pd.DataFrame,
        Y: np.ndarray,
        thresholds: Optional[List[float]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Analyze model performance at different thresholds.

        Args:
            model: Trained model
            X: Test features
            Y: True labels
            thresholds: List of thresholds to evaluate

        Returns:
            List of metric dictionaries at each threshold
        """
        if thresholds is None:
            thresholds = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]

        Y_proba = model.predict_proba(X)
        results = []

        for threshold in thresholds:
            Y_pred = (Y_proba >= threshold).astype(int)

            # Flatten for micro metrics
            Y_flat = Y.flatten()
            Y_pred_flat = Y_pred.flatten()

            precision = precision_score(Y_flat, Y_pred_flat, zero_division=0)
            recall = recall_score(Y_flat, Y_pred_flat, zero_division=0)
            f1 = f1_score(Y_flat, Y_pred_flat, zero_division=0)

            results.append({
                "threshold": threshold,
                "precision": precision,
                "recall": recall,
                "f1": f1,
            })

        return results

    def find_optimal_threshold(
        self,
        model: BaseAllergenModel,
        X: pd.DataFrame,
        Y: np.ndarray,
        metric: str = "f1",
    ) -> tuple:
        """
        Find the optimal threshold for a given metric.

        Args:
            model: Trained model
            X: Validation features
            Y: Validation labels
            metric: Metric to optimize ('f1', 'precision', 'recall')

        Returns:
            Tuple of (optimal_threshold, best_score)
        """
        thresholds = np.arange(0.1, 0.95, 0.05)
        results = self.threshold_analysis(model, X, Y, list(thresholds))

        best_score = 0.0
        best_threshold = 0.5

        for result in results:
            score = result[metric]
            if score > best_score:
                best_score = score
                best_threshold = result["threshold"]

        return best_threshold, best_score

    def compare_models(
        self,
        models: Dict[str, BaseAllergenModel],
        X: pd.DataFrame,
        Y: np.ndarray,
        threshold: Optional[float] = None,
    ) -> pd.DataFrame:
        """
        Compare multiple models on the same test set.

        Args:
            models: Dictionary of model_name -> model
            X: Test features
            Y: True labels
            threshold: Classification threshold

        Returns:
            DataFrame with comparison metrics
        """
        threshold = threshold or self.default_threshold
        comparisons = []

        for name, model in models.items():
            report = self.evaluate_model(model, X, Y, threshold)
            comparisons.append({
                "model": name,
                "macro_precision": report.macro_precision,
                "macro_recall": report.macro_recall,
                "macro_f1": report.macro_f1,
                "macro_auc": report.macro_auc,
                "micro_precision": report.micro_precision,
                "micro_recall": report.micro_recall,
                "micro_f1": report.micro_f1,
            })

        df = pd.DataFrame(comparisons)
        df = df.sort_values("macro_f1", ascending=False)
        return df

    def generate_report_text(self, report: EvaluationReport) -> str:
        """
        Generate human-readable evaluation report.

        Args:
            report: Evaluation report

        Returns:
            Formatted text report
        """
        lines = [
            "=" * 60,
            f"Model Evaluation Report",
            "=" * 60,
            f"Model: {report.model_name}",
            f"Version: {report.model_version}",
            f"Date: {report.evaluation_date.strftime('%Y-%m-%d %H:%M:%S')}",
            f"Threshold: {report.threshold}",
            "",
            "AGGREGATE METRICS",
            "-" * 40,
            f"Macro Precision: {report.macro_precision:.3f}",
            f"Macro Recall:    {report.macro_recall:.3f}",
            f"Macro F1:        {report.macro_f1:.3f}",
            f"Macro AUC:       {report.macro_auc:.3f}",
            "",
            f"Micro Precision: {report.micro_precision:.3f}",
            f"Micro Recall:    {report.micro_recall:.3f}",
            f"Micro F1:        {report.micro_f1:.3f}",
            "",
            "BEST PERFORMING ALLERGENS",
            "-" * 40,
        ]

        for name in report.best_allergens:
            if name in report.per_allergen:
                m = report.per_allergen[name]
                lines.append(f"  {name}: F1={m.f1:.3f}, P={m.precision:.3f}, R={m.recall:.3f}")

        lines.extend([
            "",
            "WORST PERFORMING ALLERGENS",
            "-" * 40,
        ])

        for name in report.worst_allergens:
            if name in report.per_allergen:
                m = report.per_allergen[name]
                lines.append(f"  {name}: F1={m.f1:.3f}, P={m.precision:.3f}, R={m.recall:.3f}")

        lines.append("=" * 60)

        return "\n".join(lines)
