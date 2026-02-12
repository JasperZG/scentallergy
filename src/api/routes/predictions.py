"""Prediction API endpoints - Core allergen prediction functionality."""

import time
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models.product import Product
from src.api.models.prediction import (
    PredictionRequest,
    PredictionResponse,
    AllergenPrediction as APIPrediction,
    BatchPredictionRequest,
    BatchPredictionResponse,
)
from src.prediction.rule_engine import RuleBasedPredictor
from src.prediction.note_normalizer import normalize_notes
from src.config import settings

router = APIRouter()


def convert_to_api_prediction(pred, cas_lookup: dict) -> APIPrediction:
    """Convert internal prediction to API response model."""
    return APIPrediction(
        allergen_id=pred.allergen_id,
        allergen_name=pred.allergen_name,
        cas_number=cas_lookup.get(pred.allergen_id),
        probability=round(pred.probability, 3),
        predicted_present=pred.probability >= 0.5,
        confidence_level=pred.confidence_level,
        concentration_min=None,  # Phase 6: Concentration prediction
        concentration_max=None,
        evidence=[
            {"type": "rule_based", "reasoning": r}
            for r in pred.reasoning[:3]  # Limit to top 3 reasons
        ],
        notes_matched=pred.contributing_notes,
    )


@router.post("/", response_model=PredictionResponse)
async def predict_allergens(
    request: PredictionRequest,
    db: Session = Depends(get_db),
):
    """
    Predict allergen presence in a perfume.

    Submit product details (notes, year, scent family) and receive
    probability scores for all 26 EU-regulated allergens.

    ### Prediction Methods
    - **Rule-based**: Uses documented chemical relationships between
      scent notes and known allergen sources
    - **Temporal awareness**: Accounts for IFRA restrictions and bans
    - **Scent family patterns**: Uses aggregate patterns from scent categories

    ### Confidence Levels
    - **High**: Multiple evidence sources, probability >= 70%
    - **Medium**: Moderate evidence, probability 40-70%
    - **Low**: Limited evidence, prediction uncertain

    ### Example Request
    ```json
    {
        "name": "Sauvage",
        "brand": "Dior",
        "notes_top": ["bergamot", "pepper"],
        "notes_heart": ["lavender", "geranium"],
        "notes_base": ["ambroxan", "cedar", "labdanum"],
        "year_released": 2015,
        "scent_family": "aromatic"
    }
    ```
    """
    # Initialize predictor
    predictor = RuleBasedPredictor(db)

    # Combine and normalize notes
    all_notes = []
    if request.notes_top:
        all_notes.extend(request.notes_top)
    if request.notes_heart:
        all_notes.extend(request.notes_heart)
    if request.notes_base:
        all_notes.extend(request.notes_base)

    normalized_notes = normalize_notes(all_notes)

    # Generate predictions
    result = predictor.predict(
        product_name=request.name,
        brand=request.brand,
        notes=normalized_notes,
        scent_family=request.scent_family,
        concentration_type=request.concentration_type,
        release_year=request.year_released,
    )

    # Build CAS number lookup
    from src.database.models.allergen import Allergen
    allergens = db.query(Allergen).all()
    cas_lookup = {a.id: a.cas_number for a in allergens}

    # Convert predictions
    api_predictions = [
        convert_to_api_prediction(p, cas_lookup)
        for p in result.predictions
    ]

    # Count risk levels
    high_risk = sum(1 for p in api_predictions if p.probability >= 0.7)
    medium_risk = sum(1 for p in api_predictions if 0.4 <= p.probability < 0.7)

    # Generate warnings
    warnings = []
    if not all_notes:
        warnings.append("No notes provided - predictions based on scent family only")
    if not request.year_released:
        warnings.append("Year not provided - temporal adjustments may be inaccurate")
    if not request.scent_family:
        warnings.append("Scent family not provided - prediction accuracy may be reduced")

    return PredictionResponse(
        product_name=request.name,
        product_brand=request.brand,
        year_released=request.year_released,
        predictions=api_predictions,
        high_risk_count=high_risk,
        medium_risk_count=medium_risk,
        model_version=settings.model_version,
        prediction_method="rule_based_v1",
        warnings=warnings,
    )


@router.post("/batch", response_model=BatchPredictionResponse)
async def batch_predict(
    request: BatchPredictionRequest,
    db: Session = Depends(get_db),
):
    """
    Analyze multiple products at once.

    Submit up to 100 products and receive allergen predictions for each.
    Useful for analyzing an entire collection or comparing products.

    ### Performance
    Batch processing is optimized - the rule engine is initialized once
    and reused for all products.
    """
    start_time = time.time()

    # Initialize predictor once for all products
    predictor = RuleBasedPredictor(db)

    # Build CAS lookup once
    from src.database.models.allergen import Allergen
    allergens = db.query(Allergen).all()
    cas_lookup = {a.id: a.cas_number for a in allergens}

    results = []
    for product in request.products:
        # Combine and normalize notes
        all_notes = []
        if product.notes_top:
            all_notes.extend(product.notes_top)
        if product.notes_heart:
            all_notes.extend(product.notes_heart)
        if product.notes_base:
            all_notes.extend(product.notes_base)

        normalized_notes = normalize_notes(all_notes)

        # Generate predictions
        result = predictor.predict(
            product_name=product.name,
            brand=product.brand,
            notes=normalized_notes,
            scent_family=product.scent_family,
            concentration_type=getattr(product, 'concentration_type', None),
            release_year=product.year_released,
        )

        # Convert predictions
        api_predictions = [
            convert_to_api_prediction(p, cas_lookup)
            for p in result.predictions
        ]

        high_risk = sum(1 for p in api_predictions if p.probability >= 0.7)
        medium_risk = sum(1 for p in api_predictions if 0.4 <= p.probability < 0.7)

        results.append(
            PredictionResponse(
                product_name=product.name,
                product_brand=product.brand,
                year_released=product.year_released,
                predictions=api_predictions,
                high_risk_count=high_risk,
                medium_risk_count=medium_risk,
                model_version=settings.model_version,
                prediction_method="rule_based_v1",
                warnings=[],
            )
        )

    elapsed_ms = (time.time() - start_time) * 1000

    return BatchPredictionResponse(
        results=results,
        total_products=len(results),
        processing_time_ms=round(elapsed_ms, 2),
    )


@router.get("/product/{product_id}", response_model=PredictionResponse)
async def predict_for_product(
    product_id: int,
    db: Session = Depends(get_db),
):
    """
    Get allergen predictions for a product already in the database.

    Uses stored product information including notes, release year,
    and scent family to generate predictions.
    """
    product = db.query(Product).filter(Product.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Initialize predictor
    predictor = RuleBasedPredictor(db)

    # Generate predictions using the product model directly
    result = predictor.predict_from_product(product)

    # Build CAS lookup
    from src.database.models.allergen import Allergen
    allergens = db.query(Allergen).all()
    cas_lookup = {a.id: a.cas_number for a in allergens}

    # Convert predictions
    api_predictions = [
        convert_to_api_prediction(p, cas_lookup)
        for p in result.predictions
    ]

    high_risk = sum(1 for p in api_predictions if p.probability >= 0.7)
    medium_risk = sum(1 for p in api_predictions if 0.4 <= p.probability < 0.7)

    return PredictionResponse(
        product_name=product.name,
        product_brand=product.brand,
        year_released=product.year_released,
        predictions=api_predictions,
        high_risk_count=high_risk,
        medium_risk_count=medium_risk,
        model_version=settings.model_version,
        prediction_method="rule_based_v1",
        warnings=[],
    )


@router.get("/explain/{product_id}/{allergen_name}")
async def explain_prediction(
    product_id: int,
    allergen_name: str,
    db: Session = Depends(get_db),
):
    """
    Get detailed explanation for a specific allergen prediction.

    Returns the full reasoning chain showing why a particular
    allergen was predicted with its probability score.
    """
    product = db.query(Product).filter(Product.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Get prediction
    predictor = RuleBasedPredictor(db)
    result = predictor.predict_from_product(product)

    # Find specific allergen
    for pred in result.predictions:
        if pred.allergen_name.lower() == allergen_name.lower():
            return {
                "product": {
                    "id": product.id,
                    "name": product.name,
                    "brand": product.brand,
                },
                "allergen": {
                    "name": pred.allergen_name,
                    "inci_name": pred.inci_name,
                },
                "prediction": {
                    "probability": pred.probability,
                    "confidence_level": pred.confidence_level,
                },
                "explanation": {
                    "contributing_notes": pred.contributing_notes,
                    "reasoning_chain": pred.reasoning,
                    "evidence_sources": pred.evidence_sources,
                },
            }

    raise HTTPException(
        status_code=404,
        detail=f"Allergen '{allergen_name}' not found in predictions"
    )


@router.post("/validate")
async def validate_predictions(
    product_id: int,
    disclosed_allergens: List[str],
    threshold: float = Query(default=0.5, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
):
    """
    Validate predictions against actual disclosed allergens.

    This endpoint is for testing and calibrating the prediction system.
    Submit a product ID and its known allergen disclosures to see
    how well the predictions match reality.

    ### Metrics Returned
    - **precision**: What fraction of predicted allergens are correct
    - **recall**: What fraction of actual allergens were predicted
    - **f1_score**: Harmonic mean of precision and recall
    - **true_positives**: Correctly predicted allergens
    - **false_positives**: Incorrectly predicted allergens
    - **false_negatives**: Missed allergens
    """
    product = db.query(Product).filter(Product.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    # Get prediction
    predictor = RuleBasedPredictor(db)
    result = predictor.predict_from_product(product)

    # Validate
    validation = predictor.validate_against_disclosed(
        predictions=result.predictions,
        disclosed_allergens=disclosed_allergens,
        threshold=threshold,
    )

    return {
        "product": {
            "id": product.id,
            "name": product.name,
            "brand": product.brand,
        },
        "validation": validation,
    }
