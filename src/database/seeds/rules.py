"""Seed data for note-to-allergen mapping rules."""

from sqlalchemy.orm import Session

from src.database.models.allergen import Allergen
from src.database.models.note_allergen_rule import NoteAllergenRule


# Note-to-allergen rules based on documented chemistry
# Sources: ISO essential oil standards, GC-MS analysis, IFRA guidelines
NOTE_ALLERGEN_RULES = [
    # Citrus notes → Limonene (85-98% probability)
    {
        "note_name": "bergamot",
        "allergen_name": "Limonene",
        "probability": 0.95,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "ISO 3519 - Bergamot oil composition (30-45% limonene)",
    },
    {
        "note_name": "lemon",
        "allergen_name": "Limonene",
        "probability": 0.95,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "ISO 855 - Lemon oil composition (60-70% limonene)",
    },
    {
        "note_name": "orange",
        "allergen_name": "Limonene",
        "probability": 0.98,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "ISO 3140 - Orange oil composition (90-96% limonene)",
    },
    {
        "note_name": "grapefruit",
        "allergen_name": "Limonene",
        "probability": 0.95,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Grapefruit oil composition (84-96% limonene)",
    },
    {
        "note_name": "lime",
        "allergen_name": "Limonene",
        "probability": 0.90,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "ISO 3809 - Lime oil composition (50-60% limonene)",
    },
    {
        "note_name": "mandarin",
        "allergen_name": "Limonene",
        "probability": 0.92,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Mandarin oil composition (65-75% limonene)",
    },
    {
        "note_name": "citrus",
        "allergen_name": "Limonene",
        "probability": 0.85,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Generic citrus note typically indicates citrus oils",
    },
    # Bergamot → Linalool
    {
        "note_name": "bergamot",
        "allergen_name": "Linalool",
        "probability": 0.80,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "ISO 3519 - Bergamot oil (15-40% linalyl acetate, linalool)",
    },
    # Lavender → Linalool (90-95% probability)
    {
        "note_name": "lavender",
        "allergen_name": "Linalool",
        "probability": 0.95,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "ISO 3515 - Lavender oil (25-45% linalool)",
    },
    {
        "note_name": "lavandin",
        "allergen_name": "Linalool",
        "probability": 0.90,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Lavandin oil composition (25-35% linalool)",
    },
    # Rose → Geraniol & Citronellol (80-90% probability)
    {
        "note_name": "rose",
        "allergen_name": "Geraniol",
        "probability": 0.85,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "ISO 9842 - Rose oil (15-22% geraniol)",
    },
    {
        "note_name": "rose",
        "allergen_name": "Citronellol",
        "probability": 0.90,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "ISO 9842 - Rose oil (20-40% citronellol)",
    },
    {
        "note_name": "geranium",
        "allergen_name": "Geraniol",
        "probability": 0.85,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Geranium oil composition (15-20% geraniol)",
    },
    {
        "note_name": "geranium",
        "allergen_name": "Citronellol",
        "probability": 0.90,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Geranium oil composition (25-35% citronellol)",
    },
    # Jasmine → Benzyl alcohol, Linalool
    {
        "note_name": "jasmine",
        "allergen_name": "Benzyl alcohol",
        "probability": 0.75,
        "confidence_level": "medium",
        "rule_type": "direct",
        "evidence_source": "Jasmine absolute composition (2-4% benzyl alcohol)",
    },
    {
        "note_name": "jasmine",
        "allergen_name": "Linalool",
        "probability": 0.70,
        "confidence_level": "medium",
        "rule_type": "direct",
        "evidence_source": "Jasmine absolute composition (3-6% linalool)",
    },
    {
        "note_name": "jasmine",
        "allergen_name": "Benzyl benzoate",
        "probability": 0.80,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Jasmine absolute composition (15-25% benzyl benzoate)",
    },
    # Cinnamon → Cinnamal, Eugenol
    {
        "note_name": "cinnamon",
        "allergen_name": "Cinnamal",
        "probability": 0.90,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Cinnamon bark oil (65-80% cinnamaldehyde)",
    },
    {
        "note_name": "cinnamon",
        "allergen_name": "Eugenol",
        "probability": 0.70,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Cinnamon leaf oil (70-85% eugenol)",
    },
    {
        "note_name": "cassia",
        "allergen_name": "Cinnamal",
        "probability": 0.92,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Cassia oil (75-90% cinnamaldehyde)",
    },
    # Clove → Eugenol
    {
        "note_name": "clove",
        "allergen_name": "Eugenol",
        "probability": 0.95,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Clove bud oil (75-90% eugenol)",
    },
    {
        "note_name": "carnation",
        "allergen_name": "Eugenol",
        "probability": 0.80,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Carnation absolute contains eugenol",
    },
    # Tonka → Coumarin
    {
        "note_name": "tonka",
        "allergen_name": "Coumarin",
        "probability": 0.95,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Tonka bean absolute (1-3% coumarin)",
    },
    {
        "note_name": "tonka bean",
        "allergen_name": "Coumarin",
        "probability": 0.95,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Tonka bean absolute (1-3% coumarin)",
    },
    {
        "note_name": "hay",
        "allergen_name": "Coumarin",
        "probability": 0.70,
        "confidence_level": "medium",
        "rule_type": "direct",
        "evidence_source": "Hay note often achieved with coumarin",
    },
    # Oakmoss (temporal rules)
    {
        "note_name": "oakmoss",
        "allergen_name": "Oakmoss extract",
        "probability": 0.95,
        "confidence_level": "high",
        "rule_type": "temporal",
        "evidence_source": "Direct material usage (pre-2010)",
        "valid_until_year": 2000,
    },
    {
        "note_name": "oakmoss",
        "allergen_name": "Oakmoss extract",
        "probability": 0.30,
        "confidence_level": "medium",
        "rule_type": "temporal",
        "evidence_source": "Reduced usage due to IFRA restrictions",
        "valid_from_year": 2001,
        "valid_until_year": 2010,
    },
    {
        "note_name": "oakmoss",
        "allergen_name": "Oakmoss extract",
        "probability": 0.05,
        "confidence_level": "low",
        "rule_type": "temporal",
        "evidence_source": "Heavily restricted, mostly synthetic alternatives",
        "valid_from_year": 2010,
    },
    # Ylang-ylang → multiple allergens
    {
        "note_name": "ylang-ylang",
        "allergen_name": "Linalool",
        "probability": 0.75,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Ylang-ylang oil (3-15% linalool)",
    },
    {
        "note_name": "ylang-ylang",
        "allergen_name": "Geraniol",
        "probability": 0.60,
        "confidence_level": "medium",
        "rule_type": "direct",
        "evidence_source": "Ylang-ylang oil (1-5% geraniol)",
    },
    {
        "note_name": "ylang-ylang",
        "allergen_name": "Benzyl benzoate",
        "probability": 0.70,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Ylang-ylang oil (5-10% benzyl benzoate)",
    },
    # Lily of the valley → HICC (pre-2021), Hydroxycitronellal
    {
        "note_name": "lily of the valley",
        "allergen_name": "HICC",
        "probability": 0.80,
        "confidence_level": "high",
        "rule_type": "temporal",
        "evidence_source": "Common synthetic muguet material",
        "valid_until_year": 2021,
    },
    {
        "note_name": "lily of the valley",
        "allergen_name": "Hydroxycitronellal",
        "probability": 0.85,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Primary lily of the valley synthetic",
    },
    {
        "note_name": "muguet",
        "allergen_name": "HICC",
        "probability": 0.80,
        "confidence_level": "high",
        "rule_type": "temporal",
        "evidence_source": "Common synthetic muguet material",
        "valid_until_year": 2021,
    },
    {
        "note_name": "muguet",
        "allergen_name": "Hydroxycitronellal",
        "probability": 0.85,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Primary lily of the valley synthetic",
    },
    # Lily → Lilial (pre-2022)
    {
        "note_name": "lily",
        "allergen_name": "Lilial",
        "probability": 0.70,
        "confidence_level": "high",
        "rule_type": "temporal",
        "evidence_source": "Common lily synthetic material",
        "valid_until_year": 2022,
    },
    # Violet/Iris → Alpha-isomethyl ionone
    {
        "note_name": "violet",
        "allergen_name": "Alpha-isomethyl ionone",
        "probability": 0.85,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Primary synthetic violet material",
    },
    {
        "note_name": "iris",
        "allergen_name": "Alpha-isomethyl ionone",
        "probability": 0.80,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Common iris synthetic material",
    },
    {
        "note_name": "orris",
        "allergen_name": "Alpha-isomethyl ionone",
        "probability": 0.75,
        "confidence_level": "medium",
        "rule_type": "direct",
        "evidence_source": "Orris formulations often include ionones",
    },
    # Rosewood → Linalool
    {
        "note_name": "rosewood",
        "allergen_name": "Linalool",
        "probability": 0.90,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Rosewood oil (80-90% linalool)",
    },
    # Neroli → Linalool, Farnesol
    {
        "note_name": "neroli",
        "allergen_name": "Linalool",
        "probability": 0.80,
        "confidence_level": "high",
        "rule_type": "direct",
        "evidence_source": "Neroli oil (30-40% linalool)",
    },
    {
        "note_name": "neroli",
        "allergen_name": "Farnesol",
        "probability": 0.60,
        "confidence_level": "medium",
        "rule_type": "direct",
        "evidence_source": "Neroli oil (2-5% farnesol)",
    },
]


def seed_note_allergen_rules(db: Session) -> int:
    """
    Seed the database with note-to-allergen mapping rules.

    Returns the number of rules added.
    """
    added = 0

    # Get allergen name to ID mapping
    allergens = db.query(Allergen).all()
    allergen_map = {a.common_name: a.id for a in allergens}

    for rule_data in NOTE_ALLERGEN_RULES:
        allergen_name = rule_data.pop("allergen_name")
        allergen_id = allergen_map.get(allergen_name)

        if not allergen_id:
            print(f"Warning: Allergen '{allergen_name}' not found, skipping rule")
            continue

        # Check if rule already exists
        existing = (
            db.query(NoteAllergenRule)
            .filter(
                NoteAllergenRule.note_name == rule_data["note_name"],
                NoteAllergenRule.allergen_id == allergen_id,
            )
            .first()
        )

        if existing:
            continue

        rule = NoteAllergenRule(
            allergen_id=allergen_id,
            **rule_data,
        )
        db.add(rule)
        added += 1

    db.commit()
    print(f"Seeded {added} note-allergen rules")
    return added
