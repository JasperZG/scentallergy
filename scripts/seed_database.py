#!/usr/bin/env python
"""
Database seeding script.

Populates the database with:
- 26 EU-regulated allergens
- Note-to-allergen mapping rules
- Regulatory events and timeline
- Cross-reactivity relationships

Usage:
    python scripts/seed_database.py
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.database.connection import SessionLocal, init_db
from src.database.seeds.allergens import seed_allergens
from src.database.seeds.rules import seed_note_allergen_rules
from src.database.seeds.regulatory import seed_regulatory_events, seed_cross_reactivity


def main():
    """Run all database seeds."""
    print("=" * 60)
    print("ScentAllergy Database Seeding")
    print("=" * 60)

    # Initialize database tables
    print("\n1. Initializing database tables...")
    init_db()
    print("   Tables created successfully")

    # Create session
    db = SessionLocal()

    try:
        # Seed allergens
        print("\n2. Seeding 26 EU-regulated allergens...")
        allergen_count = seed_allergens(db)
        print(f"   Added {allergen_count} allergens")

        # Seed note-allergen rules
        print("\n3. Seeding note-to-allergen mapping rules...")
        rule_count = seed_note_allergen_rules(db)
        print(f"   Added {rule_count} rules")

        # Seed regulatory events
        print("\n4. Seeding regulatory events...")
        event_count = seed_regulatory_events(db)
        print(f"   Added {event_count} events")

        # Seed cross-reactivity
        print("\n5. Seeding cross-reactivity relationships...")
        cr_count = seed_cross_reactivity(db)
        print(f"   Added {cr_count} relationships")

        print("\n" + "=" * 60)
        print("Database seeding complete!")
        print("=" * 60)

        # Print summary
        from src.database.models.allergen import Allergen
        from src.database.models.note_allergen_rule import NoteAllergenRule
        from src.database.models.regulatory import RegulatoryEvent, CrossReactivity

        print("\nDatabase Summary:")
        print(f"  - Allergens: {db.query(Allergen).count()}")
        print(f"  - Note-Allergen Rules: {db.query(NoteAllergenRule).count()}")
        print(f"  - Regulatory Events: {db.query(RegulatoryEvent).count()}")
        print(f"  - Cross-Reactivity: {db.query(CrossReactivity).count()}")

    except Exception as e:
        print(f"\nError during seeding: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
