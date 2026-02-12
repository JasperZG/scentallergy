"""ML-based allergen predictor with interface matching existing system."""

from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from src.config import settings
from src.ml.features.aggregator import FeatureAggregator
from src.ml.models.ensemble import EnsembleAllergenModel
from src.ml.training.persistence import ModelPersistence


@dataclass
class AllergenPrediction:
    """Prediction for a single allergen (matches rule_engine.py format)."""
    allergen_id: int
    allergen_name: str
    inci_name: str
    probability: float
    confidence_level: str
    reasoning: List[str]
    contributing_notes: List[str]
    evidence_sources: List[str]


@dataclass
class PredictionResult:
    """Complete prediction result (matches rule_engine.py format)."""
    product_id: Optional[int]
    product_name: str
    brand: str
    predictions: List[AllergenPrediction]
    prediction_date: date
    model_version: str
    temporal_context: Optional[int] = None


class MLAllergenPredictor:
    """
    ML-based allergen predictor.

    Provides the same interface as RuleBasedPredictor/AllergenInference
    for easy integration with existing system.
    """

    # INCI names for the 26 allergens
    ALLERGEN_INCI = {
        "Amyl cinnamal": "Amyl Cinnamal",
        "Benzyl alcohol": "Benzyl Alcohol",
        "Cinnamyl alcohol": "Cinnamyl Alcohol",
        "Citral": "Citral",
        "Eugenol": "Eugenol",
        "Hydroxycitronellal": "Hydroxycitronellal",
        "Isoeugenol": "Isoeugenol",
        "Amylcinnamyl alcohol": "Amylcinnamyl Alcohol",
        "Benzyl salicylate": "Benzyl Salicylate",
        "Cinnamal": "Cinnamal",
        "Coumarin": "Coumarin",
        "Geraniol": "Geraniol",
        "HICC": "Hydroxyisohexyl 3-cyclohexene carboxaldehyde",
        "Anise alcohol": "Anise Alcohol",
        "Benzyl cinnamate": "Benzyl Cinnamate",
        "Farnesol": "Farnesol",
        "Lilial": "Butylphenyl Methylpropional",
        "Linalool": "Linalool",
        "Benzyl benzoate": "Benzyl Benzoate",
        "Citronellol": "Citronellol",
        "Hexyl cinnamal": "Hexyl Cinnamal",
        "Limonene": "Limonene",
        "Methyl 2-octynoate": "Methyl 2-Octynoate",
        "Alpha-isomethyl ionone": "Alpha-Isomethyl Ionone",
        "Oakmoss extract": "Evernia Prunastri Extract",
        "Treemoss extract": "Evernia Furfuracea Extract",
    }

    def __init__(
        self,
        model_version: str = "latest",
        model_path: Optional[str] = None,
        threshold: float = 0.5,
    ):
        """
        Initialize ML predictor.

        Args:
            model_version: Model version to load ('latest' or specific version)
            model_path: Base path for models (default from settings)
            threshold: Classification threshold
        """
        self.model_path = model_path or settings.model_path
        self.threshold = threshold

        self.persistence = ModelPersistence(self.model_path)

        # Resolve version
        if model_version == "latest":
            self.model_version = self.persistence.get_latest_version()
            if self.model_version is None:
                raise ValueError("No trained models found")
        else:
            self.model_version = model_version

        # Load components
        self._load_model()

    def _load_model(self) -> None:
        """Load model components from disk."""
        # Load feature pipeline
        self.feature_aggregator = self.persistence.load_feature_pipeline(
            self.model_version
        )

        # Load manifest
        self.manifest = self.persistence.load_manifest(self.model_version)

        # Load ensemble weights
        try:
            ensemble_weights = self.persistence.load_ensemble_weights(self.model_version)
        except FileNotFoundError:
            ensemble_weights = EnsembleAllergenModel.DEFAULT_WEIGHTS

        # Create ensemble model
        self.model = EnsembleAllergenModel(weights=ensemble_weights)

        # Load individual models
        try:
            from src.ml.models.random_forest import RandomForestAllergenModel
            rf = RandomForestAllergenModel()
            rf_models = self.persistence.load_sklearn_models(self.model_version, "random_forest")
            rf.set_models(rf_models)
            self.model.add_model("random_forest", rf, ensemble_weights.get("random_forest", 0.25))
        except FileNotFoundError:
            pass

        try:
            from src.ml.models.xgboost_model import XGBoostAllergenModel
            xgb = XGBoostAllergenModel()
            xgb_models = self.persistence.load_sklearn_models(self.model_version, "xgboost")
            xgb.set_models(xgb_models)
            self.model.add_model("xgboost", xgb, ensemble_weights.get("xgboost", 0.25))
        except (FileNotFoundError, ImportError):
            pass

        self.model._is_fitted = True

    def predict(
        self,
        product_name: str,
        brand: str,
        notes_top: Optional[List[str]] = None,
        notes_heart: Optional[List[str]] = None,
        notes_base: Optional[List[str]] = None,
        scent_family: Optional[str] = None,
        concentration_type: Optional[str] = None,
        release_year: Optional[int] = None,
        product_id: Optional[int] = None,
    ) -> PredictionResult:
        """
        Predict allergens for a product.

        Args:
            product_name: Product name
            brand: Brand name
            notes_top: Top notes
            notes_heart: Heart notes
            notes_base: Base notes
            scent_family: Scent family classification
            concentration_type: Concentration type
            release_year: Year of release
            product_id: Optional product ID

        Returns:
            PredictionResult with allergen predictions
        """
        # Create product dict
        product = {
            "name": product_name,
            "brand": brand,
            "notes_top": notes_top or [],
            "notes_heart": notes_heart or [],
            "notes_base": notes_base or [],
            "scent_family": scent_family,
            "concentration_type": concentration_type,
            "year_released": release_year,
        }

        # Extract features
        X = self.feature_aggregator.transform_many([product])

        # Get predictions
        proba = self.model.predict_proba(X)[0]  # (26,)

        # Build prediction objects
        predictions = []
        allergen_names = EnsembleAllergenModel.ALLERGEN_NAMES

        for j, allergen_name in enumerate(allergen_names):
            probability = float(proba[j])

            # Determine confidence level
            if probability >= 0.7:
                confidence = "high"
            elif probability >= 0.4:
                confidence = "medium"
            else:
                confidence = "low"

            # Get contributing notes
            all_notes = (notes_top or []) + (notes_heart or []) + (notes_base or [])
            contributing = all_notes[:5]  # Top 5 notes

            pred = AllergenPrediction(
                allergen_id=j + 1,  # 1-indexed
                allergen_name=allergen_name,
                inci_name=self.ALLERGEN_INCI.get(allergen_name, allergen_name),
                probability=probability,
                confidence_level=confidence,
                reasoning=[f"ML model prediction: {probability:.1%}"],
                contributing_notes=contributing,
                evidence_sources=["ml_ensemble"],
            )
            predictions.append(pred)

        # Sort by probability
        predictions.sort(key=lambda p: p.probability, reverse=True)

        return PredictionResult(
            product_id=product_id,
            product_name=product_name,
            brand=brand,
            predictions=predictions,
            prediction_date=date.today(),
            model_version=f"ml_{self.model_version}",
            temporal_context=release_year,
        )

    def predict_from_product(self, product: Any) -> PredictionResult:
        """
        Predict from a Product object or dict.

        Args:
            product: Product object or dict

        Returns:
            PredictionResult
        """
        if isinstance(product, dict):
            return self.predict(
                product_name=product.get("name", "Unknown"),
                brand=product.get("brand", "Unknown"),
                notes_top=product.get("notes_top"),
                notes_heart=product.get("notes_heart"),
                notes_base=product.get("notes_base"),
                scent_family=product.get("scent_family"),
                concentration_type=product.get("concentration_type"),
                release_year=product.get("year_released"),
                product_id=product.get("id"),
            )
        else:
            return self.predict(
                product_name=getattr(product, "name", "Unknown"),
                brand=getattr(product, "brand", "Unknown"),
                notes_top=getattr(product, "notes_top", None),
                notes_heart=getattr(product, "notes_heart", None),
                notes_base=getattr(product, "notes_base", None),
                scent_family=getattr(product, "scent_family", None),
                concentration_type=getattr(product, "concentration_type", None),
                release_year=getattr(product, "year_released", None),
                product_id=getattr(product, "id", None),
            )

    def predict_batch(
        self, products: List[Any]
    ) -> List[PredictionResult]:
        """
        Predict for multiple products.

        Args:
            products: List of Product objects or dicts

        Returns:
            List of PredictionResults
        """
        return [self.predict_from_product(p) for p in products]

    def get_high_risk_allergens(
        self,
        result: PredictionResult,
        threshold: Optional[float] = None,
    ) -> List[AllergenPrediction]:
        """
        Get allergens above risk threshold.

        Args:
            result: Prediction result
            threshold: Risk threshold (default: 0.7)

        Returns:
            List of high-risk allergen predictions
        """
        threshold = threshold or 0.7
        return [p for p in result.predictions if p.probability >= threshold]
