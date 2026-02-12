"""Pydantic models for User API."""

from datetime import datetime, date
from typing import Optional, List, Dict, Any

from pydantic import BaseModel, Field, EmailStr, ConfigDict


class UserCreate(BaseModel):
    """Request model for creating a new user."""

    email: EmailStr
    password: str = Field(..., min_length=8)


class UserResponse(BaseModel):
    """Response model for user data."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    tier: str
    rate_limit: int

    # Allergy Profile
    known_allergen_ids: Optional[List[int]] = None
    sensitivity_level: Optional[str] = None
    patch_test_date: Optional[date] = None

    # Timestamps
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class UserProfileUpdate(BaseModel):
    """Request model for updating user allergy profile."""

    known_allergen_ids: Optional[List[int]] = Field(
        None, description="List of allergen IDs user is allergic to"
    )
    sensitivity_level: Optional[str] = Field(
        None, description="mild, moderate, or severe"
    )
    patch_test_date: Optional[date] = Field(
        None, description="Date of patch test confirmation"
    )


class RiskScoreRequest(BaseModel):
    """Request model for personalized risk score calculation."""

    product_id: Optional[int] = Field(None, description="ID of product in database")

    # Or provide product details directly
    notes_top: Optional[List[str]] = None
    notes_heart: Optional[List[str]] = None
    notes_base: Optional[List[str]] = None
    year_released: Optional[int] = None
    scent_family: Optional[str] = None


class RiskFactor(BaseModel):
    """Individual risk factor in risk score breakdown."""

    type: str = Field(..., description="direct_match, cross_reactivity, or high_concentration")
    allergen_id: int
    allergen_name: str
    contribution: float = Field(..., description="Contribution to risk score")
    probability: float = Field(..., description="Probability of allergen presence")


class RiskScoreResponse(BaseModel):
    """Response model for personalized risk score."""

    # Overall Score
    risk_score: float = Field(..., ge=0, le=100, description="Overall risk score 0-100")
    risk_level: str = Field(..., description="low, medium, or high")

    # Breakdown
    risk_factors: List[RiskFactor] = Field(
        default=[], description="Factors contributing to risk score"
    )

    # Direct Allergen Matches
    direct_allergen_matches: List[str] = Field(
        default=[], description="Allergens user is directly allergic to"
    )

    # Cross-Reactive Risks
    cross_reactive_risks: List[Dict[str, Any]] = Field(
        default=[], description="Allergens that may cause cross-reactive response"
    )

    # Recommendations
    recommendations: List[str] = Field(
        default=[], description="Safety recommendations"
    )


class ReactionLogCreate(BaseModel):
    """Request model for logging an allergic reaction."""

    product_id: Optional[int] = None
    reaction_date: Optional[date] = None
    symptoms: Optional[List[str]] = None
    severity: Optional[str] = Field(None, description="mild, moderate, or severe")
    suspected_allergen_ids: Optional[List[int]] = None
    notes: Optional[str] = None


class ReactionLogResponse(BaseModel):
    """Response model for reaction log."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    product_id: Optional[int] = None
    reaction_date: Optional[date] = None
    symptoms: Optional[List[str]] = None
    severity: Optional[str] = None
    suspected_allergen_ids: Optional[List[int]] = None
    notes: Optional[str] = None
    created_at: Optional[datetime] = None
