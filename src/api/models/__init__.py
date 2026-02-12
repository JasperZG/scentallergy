"""Pydantic models for API request/response validation."""

from src.api.models.allergen import AllergenResponse, AllergenListResponse
from src.api.models.product import (
    ProductResponse,
    ProductListResponse,
    ProductCreate,
    ProductSearch,
)
from src.api.models.prediction import (
    PredictionRequest,
    PredictionResponse,
    AllergenPrediction,
    BatchPredictionRequest,
    BatchPredictionResponse,
)
from src.api.models.user import (
    UserCreate,
    UserResponse,
    UserProfileUpdate,
    RiskScoreRequest,
    RiskScoreResponse,
)

__all__ = [
    "AllergenResponse",
    "AllergenListResponse",
    "ProductResponse",
    "ProductListResponse",
    "ProductCreate",
    "ProductSearch",
    "PredictionRequest",
    "PredictionResponse",
    "AllergenPrediction",
    "BatchPredictionRequest",
    "BatchPredictionResponse",
    "UserCreate",
    "UserResponse",
    "UserProfileUpdate",
    "RiskScoreRequest",
    "RiskScoreResponse",
]
