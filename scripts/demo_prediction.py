#!/usr/bin/env python
"""Demo script for the allergen prediction system.

This script demonstrates the rule-based prediction engine
without requiring a database connection.
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def demo_note_normalizer():
    """Demonstrate note normalization."""
    from src.prediction.note_normalizer import NoteNormalizer

    print("\n" + "="*60)
    print("NOTE NORMALIZATION DEMO")
    print("="*60)

    normalizer = NoteNormalizer()

    # Test cases
    test_notes = [
        "bergamot",
        "BERGAMOT",
        "bergamotte",
        "Italian Bergamot",
        "ylang-ylang",
        "ylang ylang",
        "rose absolute",
        "Bulgarian Rose",
        "damascus rose",
        "oakmoss",
        "oak moss",
        "mousse de chene",
    ]

    print("\nNormalization examples:")
    print("-" * 40)
    for note in test_notes:
        normalized = normalizer.normalize(note)
        category = normalizer.get_category(normalized)
        print(f"  '{note}' -> '{normalized}' ({category or 'unknown'})")

    # Test note extraction
    print("\n\nNote extraction from text:")
    print("-" * 40)
    text = "A fresh citrus opening with bergamot and lemon, leading to a floral heart of jasmine and rose, with a woody base of sandalwood and cedar."
    notes = normalizer.extract_notes_from_text(text)
    print(f"  Text: {text[:60]}...")
    print(f"  Extracted: {', '.join(notes)}")


def demo_scent_family_patterns():
    """Show scent family to allergen mappings."""
    from src.prediction.rule_engine import RuleBasedPredictor

    print("\n" + "="*60)
    print("SCENT FAMILY PATTERNS")
    print("="*60)

    families = ["citrus", "floral", "oriental", "chypre", "fougere"]

    for family in families:
        if family in RuleBasedPredictor.SCENT_FAMILY_PATTERNS:
            patterns = RuleBasedPredictor.SCENT_FAMILY_PATTERNS[family]
            print(f"\n{family.upper()}:")
            print("-" * 40)
            # Sort by probability
            sorted_patterns = sorted(patterns.items(), key=lambda x: x[1], reverse=True)
            for allergen, prob in sorted_patterns[:5]:
                print(f"  {allergen}: {prob:.0%}")


def demo_ifra_restrictions():
    """Show IFRA restrictions and bans."""
    from src.prediction.rule_engine import RuleBasedPredictor

    print("\n" + "="*60)
    print("IFRA RESTRICTIONS & BANS")
    print("="*60)

    restrictions = RuleBasedPredictor.IFRA_RESTRICTIONS

    print("\nBanned substances:")
    print("-" * 40)
    for name, data in restrictions.items():
        if "banned_year" in data:
            print(f"  {name} ({data['inci_name']})")
            print(f"    Banned: {data['banned_year']}")
            print(f"    Phase-out started: {data.get('phase_out_start', 'N/A')}")
            print(f"    Reason: {data['reason']}")
            print()

    print("Restricted substances:")
    print("-" * 40)
    for name, data in restrictions.items():
        if "restriction_year" in data and "banned_year" not in data:
            print(f"  {name} ({data['inci_name']})")
            print(f"    Restricted: {data['restriction_year']}")
            print(f"    Max concentration: {data.get('max_concentration', 'N/A')}%")
            print(f"    Reason: {data['reason']}")
            print()


def demo_concentration_factors():
    """Show concentration type factors."""
    from src.prediction.rule_engine import RuleBasedPredictor

    print("\n" + "="*60)
    print("CONCENTRATION TYPE FACTORS")
    print("="*60)

    factors = RuleBasedPredictor.CONCENTRATION_FACTORS

    print("\nConcentration types and their impact on allergen likelihood:")
    print("-" * 40)
    # Sort by factor descending
    sorted_factors = sorted(factors.items(), key=lambda x: x[1], reverse=True)
    for conc_type, factor in sorted_factors:
        if factor > 1.0:
            impact = f"+{(factor-1)*100:.0f}%"
        elif factor < 1.0:
            impact = f"{(factor-1)*100:.0f}%"
        else:
            impact = "baseline"
        print(f"  {conc_type}: {factor:.2f}x ({impact})")


def demo_simple_prediction():
    """Demonstrate a simple prediction without database."""
    print("\n" + "="*60)
    print("SAMPLE PREDICTION (WITHOUT DATABASE)")
    print("="*60)

    # Example product
    product = {
        "name": "Sauvage",
        "brand": "Dior",
        "notes": ["bergamot", "pepper", "lavender", "geranium", "ambroxan", "cedar"],
        "scent_family": "aromatic",
        "year_released": 2015,
    }

    print(f"\nProduct: {product['name']} by {product['brand']}")
    print(f"Notes: {', '.join(product['notes'])}")
    print(f"Scent Family: {product['scent_family']}")
    print(f"Year: {product['year_released']}")

    # Manual prediction logic (simplified, no database required).
    # Uses class constants from the actual rule engine for consistency.
    from src.prediction.rule_engine import RuleBasedPredictor
    from src.prediction.note_normalizer import NoteNormalizer

    normalizer = NoteNormalizer()
    predictions = {}

    # Apply scent family patterns from the canonical source
    family_patterns = RuleBasedPredictor.SCENT_FAMILY_PATTERNS.get(
        product["scent_family"], {}
    )
    for allergen, prob in family_patterns.items():
        predictions[allergen] = {"probability": prob * 0.7, "source": "scent_family"}

    # Simplified note rules for demo purposes.
    # The full rule engine loads these from the database; this subset covers
    # the most common note-to-allergen relationships for demonstration.
    note_rules = {
        "bergamot": [("Limonene", 0.95), ("Linalool", 0.40)],
        "lemon": [("Limonene", 0.90), ("Citral", 0.70)],
        "orange": [("Limonene", 0.90)],
        "pepper": [("Limonene", 0.30)],
        "lavender": [("Linalool", 0.90), ("Coumarin", 0.20)],
        "rose": [("Geraniol", 0.85), ("Citronellol", 0.85)],
        "geranium": [("Geraniol", 0.80), ("Citronellol", 0.75)],
        "jasmine": [("Benzyl Alcohol", 0.75), ("Linalool", 0.65)],
        "clove": [("Eugenol", 0.90)],
        "cinnamon": [("Cinnamal", 0.90), ("Eugenol", 0.40)],
        "tonka bean": [("Coumarin", 0.90)],
        "cedar": [("Coumarin", 0.30)],
        "oakmoss": [("Evernia Prunastri", 0.85)],
    }

    for note in product["notes"]:
        normalized = normalizer.normalize(note)
        if normalized in note_rules:
            for allergen, prob in note_rules[normalized]:
                if allergen not in predictions:
                    predictions[allergen] = {"probability": prob, "source": f"note:{note}"}
                else:
                    # Combine probabilities (noisy-OR)
                    old_prob = predictions[allergen]["probability"]
                    new_prob = 1 - (1 - old_prob) * (1 - prob)
                    predictions[allergen]["probability"] = new_prob
                    predictions[allergen]["source"] += f", note:{note}"

    # Sort by probability
    sorted_preds = sorted(
        predictions.items(),
        key=lambda x: x[1]["probability"],
        reverse=True
    )

    print("\nPredicted Allergens:")
    print("-" * 40)
    for allergen, data in sorted_preds[:10]:
        prob = data["probability"]
        confidence = "HIGH" if prob >= 0.7 else ("MEDIUM" if prob >= 0.4 else "LOW")
        print(f"  {allergen}: {prob:.1%} [{confidence}]")
        print(f"    Source: {data['source'][:60]}")


def main():
    """Run all demos."""
    print("\n" + "#"*60)
    print("#  FRAGRANCE ALLERGEN PREDICTION SYSTEM - DEMO")
    print("#"*60)

    demo_note_normalizer()
    demo_scent_family_patterns()
    demo_ifra_restrictions()
    demo_concentration_factors()
    demo_simple_prediction()

    print("\n" + "="*60)
    print("DEMO COMPLETE")
    print("="*60)
    print("\nTo run full predictions with the database:")
    print("  python -m src.prediction.cli --name 'Product' --brand 'Brand' --notes 'note1,note2'")
    print()


if __name__ == "__main__":
    main()
