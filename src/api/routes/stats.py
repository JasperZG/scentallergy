"""Statistics API endpoints - Trends and analytics."""

from typing import Optional, List, Dict, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models.product import Product
from src.database.models.allergen import Allergen
from src.database.models.disclosed_allergen import DisclosedAllergen

router = APIRouter()


@router.get("/overview")
async def get_overview(
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    Get database overview statistics.
    """
    product_count = db.query(Product).count()
    allergen_count = db.query(Allergen).count()
    disclosed_count = db.query(DisclosedAllergen).count()

    # Count by scent family
    family_counts = (
        db.query(Product.scent_family, func.count(Product.id))
        .group_by(Product.scent_family)
        .all()
    )

    # Count by decade
    decade_counts = (
        db.query(
            (Product.year_released / 10 * 10).label("decade"),
            func.count(Product.id),
        )
        .filter(Product.year_released.isnot(None))
        .group_by("decade")
        .order_by("decade")
        .all()
    )

    return {
        "total_products": product_count,
        "total_allergens": allergen_count,
        "verified_disclosures": disclosed_count,
        "products_by_scent_family": {f: c for f, c in family_counts if f},
        "products_by_decade": {int(d): c for d, c in decade_counts if d},
    }


@router.get("/allergen-prevalence")
async def get_allergen_prevalence(
    year_start: int = Query(1990, ge=1900),
    year_end: int = Query(2026, le=2030),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    Get allergen prevalence data over time.

    Returns the percentage of products containing each allergen
    by year, based on verified EU disclosures.
    """
    # Query disclosed allergens by year
    results = (
        db.query(
            Product.year_released,
            Allergen.common_name,
            func.count(DisclosedAllergen.id).label("count"),
        )
        .join(DisclosedAllergen, Product.id == DisclosedAllergen.product_id)
        .join(Allergen, Allergen.id == DisclosedAllergen.allergen_id)
        .filter(
            Product.year_released >= year_start,
            Product.year_released <= year_end,
        )
        .group_by(Product.year_released, Allergen.common_name)
        .all()
    )

    # Get total products by year
    year_totals = (
        db.query(Product.year_released, func.count(Product.id))
        .filter(
            Product.year_released >= year_start,
            Product.year_released <= year_end,
        )
        .group_by(Product.year_released)
        .all()
    )
    year_total_map = {y: c for y, c in year_totals}

    # Organize by allergen
    prevalence: Dict[str, Dict[int, float]] = {}
    for year, allergen_name, count in results:
        if allergen_name not in prevalence:
            prevalence[allergen_name] = {}
        total = year_total_map.get(year, 1)
        prevalence[allergen_name][year] = round(count / total * 100, 2)

    return {
        "year_range": {"start": year_start, "end": year_end},
        "prevalence_by_allergen": prevalence,
        "products_by_year": year_total_map,
    }


@router.get("/scent-family-trends")
async def get_scent_family_trends(
    scent_family: Optional[str] = Query(None, description="Filter by scent family"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    Get allergen trends by scent family.

    Shows which allergens are most common in each scent family.
    """
    query = (
        db.query(
            Product.scent_family,
            Allergen.common_name,
            func.count(DisclosedAllergen.id).label("count"),
        )
        .join(DisclosedAllergen, Product.id == DisclosedAllergen.product_id)
        .join(Allergen, Allergen.id == DisclosedAllergen.allergen_id)
        .filter(Product.scent_family.isnot(None))
    )

    if scent_family:
        query = query.filter(Product.scent_family.ilike(scent_family))

    results = query.group_by(Product.scent_family, Allergen.common_name).all()

    # Organize by family
    trends: Dict[str, Dict[str, int]] = {}
    for family, allergen_name, count in results:
        if family not in trends:
            trends[family] = {}
        trends[family][allergen_name] = count

    return {
        "scent_family_filter": scent_family,
        "allergen_counts_by_family": trends,
    }


@router.get("/brand-analysis")
async def get_brand_analysis(
    brand: str = Query(..., min_length=1, description="Brand name to analyze"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    Analyze allergen patterns for a specific brand.
    """
    # Get all products for brand
    products = (
        db.query(Product)
        .filter(Product.brand.ilike(f"%{brand}%"))
        .all()
    )

    if not products:
        return {
            "brand": brand,
            "product_count": 0,
            "message": "No products found for this brand",
        }

    product_ids = [p.id for p in products]

    # Get allergen disclosures
    disclosures = (
        db.query(Allergen.common_name, func.count(DisclosedAllergen.id))
        .join(DisclosedAllergen, Allergen.id == DisclosedAllergen.allergen_id)
        .filter(DisclosedAllergen.product_id.in_(product_ids))
        .group_by(Allergen.common_name)
        .order_by(func.count(DisclosedAllergen.id).desc())
        .all()
    )

    # Year distribution
    year_dist = {}
    for p in products:
        if p.year_released:
            decade = (p.year_released // 10) * 10
            year_dist[decade] = year_dist.get(decade, 0) + 1

    return {
        "brand": brand,
        "product_count": len(products),
        "most_common_allergens": [
            {"allergen": name, "count": count} for name, count in disclosures[:10]
        ],
        "products_by_decade": year_dist,
        "scent_families": list(set(p.scent_family for p in products if p.scent_family)),
    }


@router.get("/reformulations")
async def get_reformulations(
    brand: Optional[str] = Query(None, description="Filter by brand"),
    year_after: Optional[int] = Query(None, description="Only show reformulations after this year"),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """
    Get detected reformulation events.

    Reformulations are detected when the same product (name + brand)
    appears with different years or note changes.
    """
    # This is a placeholder - full implementation requires
    # comparing products with same name but different years/notes
    query = db.query(Product).filter(Product.reformulation_history.isnot(None))

    if brand:
        query = query.filter(Product.brand.ilike(f"%{brand}%"))
    if year_after:
        query = query.filter(Product.year_released >= year_after)

    products = query.limit(100).all()

    reformulations = []
    for p in products:
        if p.reformulation_history:
            reformulations.append({
                "product_name": p.name,
                "brand": p.brand,
                "current_year": p.year_released,
                "history": p.reformulation_history,
            })

    return {
        "total_detected": len(reformulations),
        "filters": {"brand": brand, "year_after": year_after},
        "reformulations": reformulations,
    }
