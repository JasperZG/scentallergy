"""Product API endpoints."""

from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from src.database.connection import get_db
from src.database.models.product import Product
from src.api.models.product import (
    ProductResponse,
    ProductListResponse,
    ProductCreate,
)

router = APIRouter()


@router.get("/", response_model=ProductListResponse)
async def list_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    brand: Optional[str] = Query(None, description="Filter by brand name"),
    scent_family: Optional[str] = Query(None, description="Filter by scent family"),
    year_min: Optional[int] = Query(None, ge=1900),
    year_max: Optional[int] = Query(None, le=2030),
    db: Session = Depends(get_db),
):
    """
    List products with optional filters.

    Supports filtering by brand, scent family, and year range.
    """
    query = db.query(Product)

    if brand:
        query = query.filter(Product.brand.ilike(f"%{brand}%"))
    if scent_family:
        query = query.filter(Product.scent_family.ilike(scent_family))
    if year_min:
        query = query.filter(Product.year_released >= year_min)
    if year_max:
        query = query.filter(Product.year_released <= year_max)

    total = query.count()
    products = query.offset(skip).limit(limit).all()

    return ProductListResponse(
        products=[ProductResponse.model_validate(p) for p in products],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/search", response_model=ProductListResponse)
async def search_products(
    q: str = Query(..., min_length=2, description="Search query"),
    brand: Optional[str] = Query(None, description="Filter by brand name"),
    scent_family: Optional[str] = Query(None, description="Filter by scent family"),
    year_min: Optional[int] = Query(None, ge=1900),
    year_max: Optional[int] = Query(None, le=2030),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """
    Search products by name or brand, with optional filters.
    """
    search_term = f"%{q}%"

    query = db.query(Product).filter(
        or_(
            Product.name.ilike(search_term),
            Product.brand.ilike(search_term),
        )
    )

    if brand:
        query = query.filter(Product.brand.ilike(f"%{brand}%"))
    if scent_family:
        query = query.filter(Product.scent_family.ilike(scent_family))
    if year_min:
        query = query.filter(Product.year_released >= year_min)
    if year_max:
        query = query.filter(Product.year_released <= year_max)

    total = query.count()
    products = query.offset(skip).limit(limit).all()

    return ProductListResponse(
        products=[ProductResponse.model_validate(p) for p in products],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{product_id}", response_model=ProductResponse)
async def get_product(
    product_id: int,
    db: Session = Depends(get_db),
):
    """
    Get detailed information about a specific product.
    """
    product = db.query(Product).filter(Product.id == product_id).first()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return ProductResponse.model_validate(product)


@router.post("/", response_model=ProductResponse, status_code=201)
async def create_product(
    product_data: ProductCreate,
    db: Session = Depends(get_db),
):
    """
    Add a new product to the database.

    User-contributed products help expand the database.
    """
    # Check for duplicates
    existing = (
        db.query(Product)
        .filter(
            Product.name == product_data.name,
            Product.brand == product_data.brand,
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Product with this name and brand already exists",
        )

    product = Product(**product_data.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)

    return ProductResponse.model_validate(product)


@router.get("/by-notes/", response_model=ProductListResponse)
async def find_products_by_notes(
    notes: List[str] = Query(..., description="Notes to search for"),
    match_all: bool = Query(False, description="Require all notes to match"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """
    Find products containing specific fragrance notes.
    """
    query = db.query(Product)

    # Build filter for notes in any position
    if match_all:
        for note in notes:
            note_lower = note.lower()
            query = query.filter(
                or_(
                    Product.notes_top.any(note_lower),
                    Product.notes_heart.any(note_lower),
                    Product.notes_base.any(note_lower),
                )
            )
    else:
        note_filters = []
        for note in notes:
            note_lower = note.lower()
            note_filters.append(Product.notes_top.any(note_lower))
            note_filters.append(Product.notes_heart.any(note_lower))
            note_filters.append(Product.notes_base.any(note_lower))
        query = query.filter(or_(*note_filters))

    total = query.count()
    products = query.offset(skip).limit(limit).all()

    return ProductListResponse(
        products=[ProductResponse.model_validate(p) for p in products],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/brands/", response_model=List[str])
async def list_brands(
    q: Optional[str] = Query(None, description="Filter brands by prefix"),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """
    List all unique brand names in the database.

    Useful for autocomplete functionality.
    """
    query = db.query(Product.brand).distinct()

    if q:
        query = query.filter(Product.brand.ilike(f"{q}%"))

    brands = query.limit(limit).all()
    return [b[0] for b in brands]


@router.get("/scent-families/", response_model=List[str])
async def list_scent_families(
    db: Session = Depends(get_db),
):
    """
    List all scent family classifications.
    """
    families = db.query(Product.scent_family).distinct().all()
    return [f[0] for f in families if f[0]]
