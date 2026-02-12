"""Pydantic models for Prediction API."""

from typing import Optional, List, Dict, Any

from pydantic import BaseModel, Field


class PredictionRequest(BaseModel):
    """Request model for allergen prediction."""

    name: str = Field(..., description="Product name")
    brand: str = Field(..., description="Brand name")
    notes_top: Optional[List[str]] = Field(default=[], description="Top notes")
    notes_heart: Optional[List[str]] = Field(default=[], description="Heart/middle notes")
    notes_base: Optional[List[str]] = Field(default=[], description="Base notes")
    year_released: Optional[int] = Field(None, ge=1900, le=2030, description="Year released")
    concentration_type: Optional[str] = Field(None, description="Parfum, EdP, EdT, EdC")
    scent_family: Optional[str] = Field(None, description="Scent family classification")


class AllergenPrediction(BaseModel):
    """Individual allergen prediction result."""

    allergen_id: int
    allergen_name: str
    cas_number: Optional[str] = None

    # Prediction Results
    probability: float = Field(..., ge=0, le=1, description="Probability of presence (0-1)")
    predicted_present: bool = Field(..., description="Whether allergen is predicted present")
    confidence_level: str = Field(..., description="high, medium, or low")

    # Concentration Estimates
    concentration_min: Optional[float] = Field(None, description="Estimated min concentration %")
    concentration_max: Optional[float] = Field(None, description="Estimated max concentration %")

    # Explainability
    evidence: List[Dict[str, Any]] = Field(
        default=[], description="Evidence for this prediction"
    )
    notes_matched: List[str] = Field(
        default=[], description="Notes that triggered this prediction"
    )


class PredictionResponse(BaseModel):
    """Response model for allergen prediction."""

    product_name: str
    product_brand: str
    year_released: Optional[int] = None

    # All 26 allergen predictions
    predictions: List[AllergenPrediction]

    # Summary
    high_risk_count: int = Field(..., description="Number of allergens with high probability")
    medium_risk_count: int = Field(..., description="Number of allergens with medium probability")

    # Model Information
    model_version: str
    prediction_method: str = Field(..., description="rule_based, ml, or ensemble")

    # Warnings
    warnings: List[str] = Field(
        default=[], description="Any warnings about the prediction"
    )


class BatchPredictionRequest(BaseModel):
    """Request model for batch allergen predictions."""

    products: List[PredictionRequest] = Field(
        ..., min_length=1, max_length=100, description="List of products to analyze"
    )


class BatchPredictionResponse(BaseModel):
    """Response model for batch predictions."""

    results: List[PredictionResponse]
    total_products: int
    processing_time_ms: float


class ProductRiskSummary(BaseModel):
    """Quick risk summary for a product."""

    product_id: int
    product_name: str
    product_brand: str
    risk_level: str = Field(..., description="low, medium, or high")
    high_probability_allergens: List[str]
    total_allergens_detected: int
