"""Command-line interface for allergen predictions.

Provides a simple CLI for running predictions without starting the API server.

Usage:
    python -m src.prediction.cli --name "Sauvage" --brand "Dior" \
        --notes "bergamot,pepper,lavender,ambroxan" \
        --year 2015 --family "aromatic"
"""

import argparse
import json
import sys
from typing import List, Optional

from src.database.connection import SessionLocal
from src.prediction.inference import AllergenInference
from src.prediction.note_normalizer import normalize_notes


def main():
    parser = argparse.ArgumentParser(
        description="Predict allergens in fragrances",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic prediction
  python -m src.prediction.cli --name "Sauvage" --brand "Dior" \\
      --notes "bergamot,pepper,lavender,ambroxan"

  # With full details
  python -m src.prediction.cli --name "Aventus" --brand "Creed" \\
      --notes "pineapple,bergamot,birch,musk" \\
      --year 2010 --family "woody" --concentration "Eau de Parfum"

  # Output as JSON
  python -m src.prediction.cli --name "Light Blue" --brand "D&G" \\
      --notes "lemon,apple,jasmine,cedar" --json

  # Show only high-risk allergens
  python -m src.prediction.cli --name "Angel" --brand "Mugler" \\
      --notes "chocolate,caramel,vanilla,patchouli" --threshold 0.7
        """
    )

    # Required arguments
    parser.add_argument(
        "--name", "-n",
        required=True,
        help="Product name"
    )
    parser.add_argument(
        "--brand", "-b",
        required=True,
        help="Brand name"
    )
    parser.add_argument(
        "--notes",
        required=True,
        help="Comma-separated list of notes (e.g., 'bergamot,lavender,musk')"
    )

    # Optional arguments
    parser.add_argument(
        "--year", "-y",
        type=int,
        help="Year released (e.g., 2015)"
    )
    parser.add_argument(
        "--family", "-f",
        help="Scent family (e.g., 'citrus', 'woody', 'oriental')"
    )
    parser.add_argument(
        "--concentration", "-c",
        help="Concentration type (e.g., 'Eau de Parfum', 'Eau de Toilette')"
    )

    # Output options
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON"
    )
    parser.add_argument(
        "--threshold", "-t",
        type=float,
        default=0.0,
        help="Only show allergens above this probability (0-1)"
    )
    parser.add_argument(
        "--top",
        type=int,
        default=None,
        help="Show only top N predictions by probability"
    )
    parser.add_argument(
        "--explain",
        action="store_true",
        help="Show detailed explanations for predictions"
    )

    args = parser.parse_args()

    # Parse notes
    notes = [n.strip() for n in args.notes.split(",") if n.strip()]
    normalized_notes = normalize_notes(notes)

    # Run prediction
    db = SessionLocal()
    try:
        inference = AllergenInference(db)
        result = inference.predict_from_notes(
            product_name=args.name,
            brand=args.brand,
            notes=normalized_notes,
            scent_family=args.family,
            concentration_type=args.concentration,
            release_year=args.year,
        )

        # Filter by threshold
        predictions = [
            p for p in result.predictions
            if p.probability >= args.threshold
        ]

        # Limit to top N
        if args.top:
            predictions = predictions[:args.top]

        if args.json:
            # JSON output
            output = {
                "product": {
                    "name": result.product_name,
                    "brand": result.brand,
                    "year": result.temporal_context,
                },
                "predictions": [p.to_dict() for p in predictions],
                "summary": result.get_summary(),
            }
            print(json.dumps(output, indent=2))
        else:
            # Human-readable output
            print(f"\n{'='*60}")
            print(f"Allergen Predictions for: {result.product_name}")
            print(f"Brand: {result.brand}")
            if result.temporal_context:
                print(f"Year: {result.temporal_context}")
            print(f"{'='*60}\n")

            if not predictions:
                print("No allergens predicted above threshold.")
            else:
                # Group by confidence
                high = [p for p in predictions if p.confidence_level == "high"]
                medium = [p for p in predictions if p.confidence_level == "medium"]
                low = [p for p in predictions if p.confidence_level == "low"]

                if high:
                    print("HIGH CONFIDENCE:")
                    print("-" * 40)
                    for p in high:
                        print(f"  {p.allergen_name}: {p.probability:.1%}")
                        if p.contributing_notes:
                            print(f"    Notes: {', '.join(p.contributing_notes[:3])}")
                        if args.explain and p.reasoning:
                            print(f"    Reasoning:")
                            for r in p.reasoning[:2]:
                                print(f"      - {r}")
                    print()

                if medium:
                    print("MEDIUM CONFIDENCE:")
                    print("-" * 40)
                    for p in medium:
                        print(f"  {p.allergen_name}: {p.probability:.1%}")
                        if p.contributing_notes:
                            print(f"    Notes: {', '.join(p.contributing_notes[:3])}")
                        if args.explain and p.reasoning:
                            print(f"    Reasoning:")
                            for r in p.reasoning[:2]:
                                print(f"      - {r}")
                    print()

                if low and args.threshold < 0.4:
                    print("LOW CONFIDENCE:")
                    print("-" * 40)
                    for p in low:
                        print(f"  {p.allergen_name}: {p.probability:.1%}")
                    print()

            # Summary
            summary = result.get_summary()
            print(f"{'='*60}")
            print(f"Summary: {summary['high_probability_count']} high-risk, "
                  f"{summary['medium_probability_count']} medium-risk allergens")
            print(f"Model: {result.model_version}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
