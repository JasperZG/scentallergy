"""Prediction engine module for allergen inference.

This module provides the rule-based prediction system that maps
scent notes, scent families, and temporal context to allergen
probability predictions.

Example usage:
    from src.prediction import quick_predict

    result = quick_predict(
        product_name="Sauvage",
        brand="Dior",
        notes=["bergamot", "lavender", "ambroxan"],
        scent_family="aromatic",
        release_year=2015,
    )

    print(result["summary"])
"""

from src.prediction.rule_engine import (
    RuleBasedPredictor,
    AllergenPrediction,
    PredictionResult,
)
from src.prediction.inference import (
    AllergenInference,
    allergen_inference,
    quick_predict,
)
from src.prediction.note_normalizer import (
    NoteNormalizer,
    normalize_note,
    normalize_notes,
    get_normalizer,
)
from src.prediction.validation import (
    PredictionValidator,
    ValidationResult,
    ValidationReport,
    run_validation,
)

__all__ = [
    # Rule engine
    "RuleBasedPredictor",
    "AllergenPrediction",
    "PredictionResult",
    # Inference
    "AllergenInference",
    "allergen_inference",
    "quick_predict",
    # Note normalization
    "NoteNormalizer",
    "normalize_note",
    "normalize_notes",
    "get_normalizer",
    # Validation
    "PredictionValidator",
    "ValidationResult",
    "ValidationReport",
    "run_validation",
]
