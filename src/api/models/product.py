"""Pydantic models for Product API."""

from datetime import datetime
from typing import Optional, List, Any

from pydantic import BaseModel, ConfigDict, Field


class ProductCreate(BaseModel):
    """Request model for creating a new product."""

    name: str = Field(..., min_length=1, max_length=255)
    brand: str = Field(..., min_length=1, max_length=150)
    year_released: Optional[int] = Field(None, ge=1900, le=2030)
    scent_family: Optional[str] = None
    concentration_type: Optional[str] = None
    gender_target: Optional[str] = None
    price_tier: Optional[str] = None
    notes_top: Optional[List[str]] = None
    notes_heart: Optional[List[str]] = None
    notes_base: Optional[List[str]] = None
    marketing_description: Optional[str] = None
    marketed_region: Optional[str] = None
    fragrantica_id: Optional[int] = None
    fragrantica_url: Optional[str] = None


class ProductResponse(BaseModel):
    """Response model for product data."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    brand: str
    year_released: Optional[int] = None

    # Classification
    scent_family: Optional[str] = None
    concentration_type: Optional[str] = None
    gender_target: Optional[str] = None
    price_tier: Optional[str] = None

    # Note Pyramid
    notes_top: Optional[List[str]] = None
    notes_heart: Optional[List[str]] = None
    notes_base: Optional[List[str]] = None

    # Description
    marketing_description: Optional[str] = None

    # Status
    marketed_region: Optional[str] = None
    is_in_production: bool = True

    # Reformulation
    reformulation_history: Optional[Any] = None

    # External References
    fragrantica_id: Optional[int] = None
    fragrantica_url: Optional[str] = None
    basenotes_id: Optional[int] = None

    # Computed Properties
    note_count: Optional[int] = None
    era: Optional[str] = None
    concentration_strength: Optional[int] = None

    # Timestamps
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class ProductListResponse(BaseModel):
    """Response model for list of products."""

    products: List[ProductResponse]
    total: int
    skip: int
    limit: int


class ProductSearch(BaseModel):
    """Request model for product search."""

    brand: Optional[str] = None
    name: Optional[str] = None
    year_min: Optional[int] = Field(None, ge=1900)
    year_max: Optional[int] = Field(None, le=2030)
    scent_family: Optional[str] = None
    concentration_type: Optional[str] = None
    gender_target: Optional[str] = None
    contains_notes: Optional[List[str]] = None
    skip: int = Field(0, ge=0)
    limit: int = Field(50, ge=1, le=200)


class ProductSummary(BaseModel):
    """Condensed product info for embedding in other responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    brand: str
    year_released: Optional[int] = None
    scent_family: Optional[str] = None
