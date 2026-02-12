"""Allergen API endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models.allergen import Allergen
from src.api.models.allergen import AllergenResponse, AllergenListResponse

router = APIRouter()


@router.get("/", response_model=AllergenListResponse)
async def list_allergens(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(26, ge=1, le=100, description="Maximum number of records to return"),
    restricted_only: bool = Query(False, description="Only return restricted/banned allergens"),
    db: Session = Depends(get_db),
):
    """
    List all 26 EU-regulated fragrance allergens.

    Returns comprehensive information including:
    - Chemical properties (CAS number, molecular formula, SMILES)
    - Scent profiles and natural sources
    - Regulatory status (restriction/ban information)
    - Clinical sensitization rates
    """
    query = db.query(Allergen)

    if restricted_only:
        query = query.filter(Allergen.ifra_restriction_status.in_(["restricted", "banned"]))

    total = query.count()
    allergens = query.offset(skip).limit(limit).all()

    return AllergenListResponse(
        allergens=[AllergenResponse.model_validate(a) for a in allergens],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{allergen_id}", response_model=AllergenResponse)
async def get_allergen(
    allergen_id: int,
    db: Session = Depends(get_db),
):
    """
    Get detailed information about a specific allergen.

    Includes:
    - Full chemical data
    - Natural sources
    - Regulatory history
    - Cross-reactivity information
    """
    allergen = db.query(Allergen).filter(Allergen.id == allergen_id).first()

    if not allergen:
        raise HTTPException(status_code=404, detail="Allergen not found")

    return AllergenResponse.model_validate(allergen)


@router.get("/by-cas/{cas_number}", response_model=AllergenResponse)
async def get_allergen_by_cas(
    cas_number: str,
    db: Session = Depends(get_db),
):
    """
    Look up an allergen by its CAS registry number.

    CAS numbers are unique identifiers for chemical compounds.
    Example: 78-70-6 for Linalool
    """
    allergen = db.query(Allergen).filter(Allergen.cas_number == cas_number).first()

    if not allergen:
        raise HTTPException(
            status_code=404, detail=f"Allergen with CAS {cas_number} not found"
        )

    return AllergenResponse.model_validate(allergen)


@router.get("/by-name/{name}", response_model=AllergenResponse)
async def get_allergen_by_name(
    name: str,
    db: Session = Depends(get_db),
):
    """
    Look up an allergen by common name (case-insensitive).

    Examples: limonene, linalool, coumarin
    """
    allergen = (
        db.query(Allergen)
        .filter(Allergen.common_name.ilike(name))
        .first()
    )

    if not allergen:
        raise HTTPException(
            status_code=404, detail=f"Allergen '{name}' not found"
        )

    return AllergenResponse.model_validate(allergen)


@router.get("/search/", response_model=AllergenListResponse)
async def search_allergens(
    q: str = Query(..., min_length=2, description="Search query"),
    db: Session = Depends(get_db),
):
    """
    Search allergens by name, INCI name, or scent profile.
    """
    search_term = f"%{q}%"

    allergens = (
        db.query(Allergen)
        .filter(
            (Allergen.common_name.ilike(search_term))
            | (Allergen.inci_name.ilike(search_term))
        )
        .all()
    )

    return AllergenListResponse(
        allergens=[AllergenResponse.model_validate(a) for a in allergens],
        total=len(allergens),
        skip=0,
        limit=len(allergens),
    )
