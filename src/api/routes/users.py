"""User API endpoints - Profiles, risk scoring, and reaction logs."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models.user import UserProfile, ReactionLog
from src.database.models.allergen import Allergen
from src.api.models.user import (
    UserCreate,
    UserResponse,
    UserProfileUpdate,
    RiskScoreRequest,
    RiskScoreResponse,
    RiskFactor,
    ReactionLogCreate,
    ReactionLogResponse,
)

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
):
    """
    Create a new user account.
    """
    # Check if email already exists
    existing = db.query(UserProfile).filter(UserProfile.email == user_data.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    hashed_password = pwd_context.hash(user_data.password)

    user = UserProfile(
        email=user_data.email,
        hashed_password=hashed_password,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return UserResponse.model_validate(user)


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    db: Session = Depends(get_db),
):
    """
    Get user profile information.
    """
    user = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return UserResponse.model_validate(user)


@router.patch("/{user_id}/profile", response_model=UserResponse)
async def update_profile(
    user_id: int,
    profile_data: UserProfileUpdate,
    db: Session = Depends(get_db),
):
    """
    Update user's allergy profile.

    Set known allergen IDs, sensitivity level, and patch test date.
    """
    user = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Update fields if provided
    if profile_data.known_allergen_ids is not None:
        user.known_allergen_ids = profile_data.known_allergen_ids
    if profile_data.sensitivity_level is not None:
        user.sensitivity_level = profile_data.sensitivity_level
    if profile_data.patch_test_date is not None:
        user.patch_test_date = profile_data.patch_test_date

    db.commit()
    db.refresh(user)

    return UserResponse.model_validate(user)


@router.post("/{user_id}/risk-score", response_model=RiskScoreResponse)
async def calculate_risk_score(
    user_id: int,
    request: RiskScoreRequest,
    db: Session = Depends(get_db),
):
    """
    Calculate personalized risk score for a product.

    Takes into account:
    - User's known allergen sensitivities
    - Predicted allergen content of product
    - Cross-reactivity relationships
    - Sensitivity level (mild/moderate/severe)
    """
    user = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.known_allergen_ids:
        return RiskScoreResponse(
            risk_score=0.0,
            risk_level="low",
            risk_factors=[],
            direct_allergen_matches=[],
            cross_reactive_risks=[],
            recommendations=["No known allergies in profile - add your allergen sensitivities for personalized risk scoring"],
        )

    # Get allergen details
    known_allergens = (
        db.query(Allergen)
        .filter(Allergen.id.in_(user.known_allergen_ids))
        .all()
    )

    # TODO: Get predictions for the product (using prediction service)
    # For now, return placeholder response
    severity_multiplier = {
        "mild": 1.0,
        "moderate": 1.5,
        "severe": 2.0,
    }.get(user.sensitivity_level or "moderate", 1.5)

    risk_score = len(known_allergens) * 10 * severity_multiplier
    risk_score = min(100, risk_score)

    if risk_score >= 60:
        risk_level = "high"
    elif risk_score >= 30:
        risk_level = "medium"
    else:
        risk_level = "low"

    recommendations = []
    if risk_level == "high":
        recommendations.append("This product may contain multiple allergens you're sensitive to")
        recommendations.append("Consider patch testing before use")
    elif risk_level == "medium":
        recommendations.append("Exercise caution - some potential allergen matches")

    return RiskScoreResponse(
        risk_score=round(risk_score, 1),
        risk_level=risk_level,
        risk_factors=[],  # TODO: Populate with actual risk factors
        direct_allergen_matches=[a.common_name for a in known_allergens],
        cross_reactive_risks=[],  # TODO: Add cross-reactivity analysis
        recommendations=recommendations,
    )


@router.post("/{user_id}/reactions", response_model=ReactionLogResponse, status_code=201)
async def log_reaction(
    user_id: int,
    reaction_data: ReactionLogCreate,
    db: Session = Depends(get_db),
):
    """
    Log an allergic reaction to a product.

    Helps improve predictions and track personal reaction history.
    """
    user = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    reaction = ReactionLog(
        user_id=user_id,
        product_id=reaction_data.product_id,
        reaction_date=reaction_data.reaction_date,
        symptoms=reaction_data.symptoms,
        severity=reaction_data.severity,
        suspected_allergen_ids=reaction_data.suspected_allergen_ids,
        notes=reaction_data.notes,
    )

    db.add(reaction)
    db.commit()
    db.refresh(reaction)

    return ReactionLogResponse.model_validate(reaction)


@router.get("/{user_id}/reactions", response_model=List[ReactionLogResponse])
async def get_reactions(
    user_id: int,
    db: Session = Depends(get_db),
):
    """
    Get all reaction logs for a user.
    """
    user = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    reactions = db.query(ReactionLog).filter(ReactionLog.user_id == user_id).all()

    return [ReactionLogResponse.model_validate(r) for r in reactions]
