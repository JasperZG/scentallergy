"""Seed data for regulatory events and cross-reactivity."""

from datetime import date
from sqlalchemy.orm import Session

from src.database.models.allergen import Allergen
from src.database.models.regulatory import RegulatoryEvent, CrossReactivity


# Key regulatory events affecting fragrance allergens
REGULATORY_EVENTS = [
    {
        "event_date": date(1999, 1, 1),
        "event_type": "disclosure_requirement",
        "description": "EU Cosmetics Directive first mentions fragrance allergens",
        "source_document": "EU Cosmetics Directive 76/768/EEC Amendment",
    },
    {
        "event_date": date(2001, 1, 1),
        "event_type": "restriction",
        "affected_allergen_names": ["Oakmoss extract", "Treemoss extract"],
        "previous_limit": None,
        "new_limit": 0.001,
        "description": "First oakmoss restrictions begin (limit 0.1% in final product)",
        "source_document": "IFRA 40th Amendment",
    },
    {
        "event_date": date(2003, 3, 11),
        "event_type": "disclosure_requirement",
        "description": "EU requires disclosure of 26 allergens above thresholds",
        "source_document": "EU Cosmetics Directive 2003/15/EC (7th Amendment)",
    },
    {
        "event_date": date(2009, 11, 30),
        "event_type": "disclosure_requirement",
        "description": "Regulation (EC) No 1223/2009 codifies allergen disclosure",
        "source_document": "EU Regulation 1223/2009",
    },
    {
        "event_date": date(2017, 10, 12),
        "event_type": "restriction",
        "affected_allergen_names": ["Oakmoss extract", "Treemoss extract"],
        "previous_limit": 0.001,
        "new_limit": 0.0001,
        "description": "Further oakmoss restrictions (reduced to 0.01% chloroatranol)",
        "source_document": "IFRA 49th Amendment",
    },
    {
        "event_date": date(2020, 8, 1),
        "event_type": "ban",
        "affected_allergen_names": ["HICC"],
        "description": "HICC (Lyral) ban announced with phase-out period",
        "source_document": "EU Commission Regulation 2020/1182",
    },
    {
        "event_date": date(2021, 8, 31),
        "event_type": "ban",
        "affected_allergen_names": ["HICC"],
        "new_limit": 0,
        "description": "HICC (Lyral) ban takes effect - complete prohibition",
        "source_document": "EU Commission Regulation 2020/1182",
    },
    {
        "event_date": date(2022, 3, 1),
        "event_type": "ban",
        "affected_allergen_names": ["Lilial"],
        "new_limit": 0,
        "description": "Lilial (BMHCA) ban takes effect - complete prohibition",
        "source_document": "EU Commission Regulation 2021/1902",
    },
]

# Cross-reactivity relationships from clinical literature
CROSS_REACTIVITY_DATA = [
    {
        "allergen_a_name": "Geraniol",
        "allergen_b_name": "Citronellol",
        "reactivity_probability": 0.65,
        "evidence_source": "Both rose alcohols, structurally similar monoterpenoids",
    },
    {
        "allergen_a_name": "Eugenol",
        "allergen_b_name": "Isoeugenol",
        "reactivity_probability": 0.75,
        "evidence_source": "Nearly identical structures - propenylphenol isomers",
    },
    {
        "allergen_a_name": "Cinnamal",
        "allergen_b_name": "Cinnamyl alcohol",
        "reactivity_probability": 0.60,
        "evidence_source": "Oxidation/reduction relationship, similar epitopes",
    },
    {
        "allergen_a_name": "Linalool",
        "allergen_b_name": "Geraniol",
        "reactivity_probability": 0.40,
        "evidence_source": "Both monoterpene alcohols, some structural similarity",
    },
    {
        "allergen_a_name": "Hydroxycitronellal",
        "allergen_b_name": "Citronellol",
        "reactivity_probability": 0.50,
        "evidence_source": "Related structures - hydroxycitronellal derived from citronellol",
    },
]


def seed_regulatory_events(db: Session) -> int:
    """
    Seed the database with regulatory events.

    Returns the number of events added.
    """
    added = 0

    # Get allergen name to ID mapping
    allergens = db.query(Allergen).all()
    allergen_map = {a.common_name: a.id for a in allergens}

    for event_data in REGULATORY_EVENTS:
        # Convert allergen names to IDs
        affected_names = event_data.pop("affected_allergen_names", [])
        affected_ids = [allergen_map.get(name) for name in affected_names if allergen_map.get(name)]

        # Check if event already exists
        existing = (
            db.query(RegulatoryEvent)
            .filter(
                RegulatoryEvent.event_date == event_data["event_date"],
                RegulatoryEvent.event_type == event_data["event_type"],
            )
            .first()
        )

        if existing:
            continue

        event = RegulatoryEvent(
            affected_allergen_ids=affected_ids if affected_ids else None,
            **event_data,
        )
        db.add(event)
        added += 1

    db.commit()
    print(f"Seeded {added} regulatory events")
    return added


def seed_cross_reactivity(db: Session) -> int:
    """
    Seed the database with cross-reactivity relationships.

    Returns the number of relationships added.
    """
    added = 0

    # Get allergen name to ID mapping
    allergens = db.query(Allergen).all()
    allergen_map = {a.common_name: a.id for a in allergens}

    for cr_data in CROSS_REACTIVITY_DATA:
        allergen_a_id = allergen_map.get(cr_data["allergen_a_name"])
        allergen_b_id = allergen_map.get(cr_data["allergen_b_name"])

        if not allergen_a_id or not allergen_b_id:
            print(f"Warning: Allergen not found for cross-reactivity, skipping")
            continue

        # Check if relationship already exists
        existing = (
            db.query(CrossReactivity)
            .filter(
                CrossReactivity.allergen_a_id == allergen_a_id,
                CrossReactivity.allergen_b_id == allergen_b_id,
            )
            .first()
        )

        if existing:
            continue

        cr = CrossReactivity(
            allergen_a_id=allergen_a_id,
            allergen_b_id=allergen_b_id,
            reactivity_probability=cr_data["reactivity_probability"],
            evidence_source=cr_data["evidence_source"],
        )
        db.add(cr)
        added += 1

    db.commit()
    print(f"Seeded {added} cross-reactivity relationships")
    return added
