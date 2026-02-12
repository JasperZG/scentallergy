"""Pydantic models for Allergen API."""

from datetime import datetime, date
from typing import Optional, List

from pydantic import BaseModel, ConfigDict


class AllergenResponse(BaseModel):
    """Response model for allergen data."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    common_name: str
    inci_name: str
    cas_number: Optional[str] = None

    # Chemical Properties
    molecular_formula: Optional[str] = None
    molecular_weight: Optional[float] = None
    smiles: Optional[str] = None

    # Scent Information
    scent_profile: Optional[List[str]] = None
    natural_sources: Optional[List[str]] = None

    # Concentration Data
    typical_concentration_min: Optional[float] = None
    typical_concentration_max: Optional[float] = None

    # Clinical Data
    sensitization_rate: Optional[float] = None

    # Regulatory Information
    eu_disclosure_threshold: Optional[float] = None
    ifra_restriction_status: Optional[str] = None
    ifra_restriction_date: Optional[date] = None

    # External References
    pubchem_cid: Optional[int] = None

    # Timestamps
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class AllergenListResponse(BaseModel):
    """Response model for list of allergens."""

    allergens: List[AllergenResponse]
    total: int
    skip: int
    limit: int


class AllergenSummary(BaseModel):
    """Condensed allergen info for embedding in other responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    common_name: str
    cas_number: Optional[str] = None
    ifra_restriction_status: Optional[str] = None
