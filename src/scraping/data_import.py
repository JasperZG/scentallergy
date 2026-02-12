"""Import scraped data into the database."""

import json
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session
from tqdm import tqdm

from src.database.connection import SessionLocal
from src.database.models.product import Product
from src.database.models.allergen import Allergen
from src.database.models.disclosed_allergen import DisclosedAllergen


class DataImporter:
    """
    Import scraped product and allergen data into the database.

    Handles:
    - Fragrantica product data
    - EU retailer allergen disclosures
    - Deduplication and matching
    """

    def __init__(self, db: Optional[Session] = None):
        self.db = db or SessionLocal()
        self._allergen_cache: Dict[str, int] = {}
        self._load_allergen_cache()

    def _load_allergen_cache(self) -> None:
        """Load allergen name to ID mapping."""
        allergens = self.db.query(Allergen).all()
        for a in allergens:
            # Multiple keys for matching
            self._allergen_cache[a.common_name.lower()] = a.id
            self._allergen_cache[a.inci_name.lower()] = a.id
            if a.cas_number:
                self._allergen_cache[a.cas_number] = a.id

    def import_fragrantica_data(
        self,
        file_path: Path,
        batch_size: int = 100,
    ) -> Dict[str, int]:
        """
        Import Fragrantica scraped data.

        Args:
            file_path: Path to JSON file with scraped products
            batch_size: Number of products to commit at once

        Returns:
            Statistics dictionary
        """
        with open(file_path) as f:
            products = json.load(f)

        stats = {
            "total": len(products),
            "imported": 0,
            "skipped": 0,
            "errors": 0,
        }

        for i, product_data in enumerate(tqdm(products, desc="Importing products")):
            try:
                result = self._import_product(product_data)
                if result:
                    stats["imported"] += 1
                else:
                    stats["skipped"] += 1

                # Commit in batches
                if (i + 1) % batch_size == 0:
                    self.db.commit()

            except Exception as e:
                print(f"Error importing product: {e}")
                stats["errors"] += 1
                self.db.rollback()

        # Final commit
        self.db.commit()

        print(f"\nImport complete: {stats['imported']} imported, "
              f"{stats['skipped']} skipped, {stats['errors']} errors")

        return stats

    def _import_product(self, data: Dict[str, Any]) -> Optional[Product]:
        """Import a single product."""
        name = data.get("name")
        brand = data.get("brand")

        if not name or not brand:
            return None

        # Check for existing product
        existing = (
            self.db.query(Product)
            .filter(
                Product.name == name,
                Product.brand == brand,
            )
            .first()
        )

        if existing:
            # Update existing product
            self._update_product(existing, data)
            return existing

        # Create new product
        product = Product(
            name=name,
            brand=brand,
            year_released=data.get("year_released"),
            scent_family=data.get("scent_family"),
            concentration_type=data.get("concentration_type"),
            gender_target=data.get("gender_target"),
            price_tier=data.get("price_tier"),
            notes_top=data.get("notes_top", []),
            notes_heart=data.get("notes_heart", []),
            notes_base=data.get("notes_base", []),
            marketing_description=data.get("marketing_description"),
            is_in_production=data.get("is_in_production", True),
            fragrantica_id=data.get("fragrantica_id"),
            fragrantica_url=data.get("fragrantica_url"),
            basenotes_id=data.get("basenotes_id"),
            source_urls=data.get("source_urls", []),
        )

        self.db.add(product)
        return product

    def _update_product(self, product: Product, data: Dict[str, Any]) -> None:
        """Update existing product with new data."""
        # Only update fields that are currently empty
        if not product.year_released and data.get("year_released"):
            product.year_released = data["year_released"]

        if not product.notes_top and data.get("notes_top"):
            product.notes_top = data["notes_top"]
            product.notes_heart = data.get("notes_heart", [])
            product.notes_base = data.get("notes_base", [])

        if not product.fragrantica_id and data.get("fragrantica_id"):
            product.fragrantica_id = data["fragrantica_id"]
            product.fragrantica_url = data.get("fragrantica_url")

    def import_allergen_disclosures(
        self,
        file_path: Path,
        batch_size: int = 100,
    ) -> Dict[str, int]:
        """
        Import allergen disclosure data from EU retailers.

        This is ground truth data for supervised learning.

        Args:
            file_path: Path to JSON file with disclosure data
            batch_size: Number of records to commit at once

        Returns:
            Statistics dictionary
        """
        with open(file_path) as f:
            products = json.load(f)

        stats = {
            "total_products": len(products),
            "matched_products": 0,
            "total_disclosures": 0,
            "new_disclosures": 0,
            "errors": 0,
        }

        for i, product_data in enumerate(tqdm(products, desc="Importing disclosures")):
            try:
                result = self._import_disclosure(product_data)
                if result:
                    stats["matched_products"] += 1
                    stats["new_disclosures"] += result

                # Commit in batches
                if (i + 1) % batch_size == 0:
                    self.db.commit()

            except Exception as e:
                print(f"Error importing disclosure: {e}")
                stats["errors"] += 1
                self.db.rollback()

        self.db.commit()

        print(f"\nImport complete: {stats['matched_products']} products matched, "
              f"{stats['new_disclosures']} disclosures added")

        return stats

    def _import_disclosure(self, data: Dict[str, Any]) -> int:
        """Import allergen disclosures for a product."""
        name = data.get("name")
        brand = data.get("brand")
        disclosed = data.get("disclosed_allergens", [])

        if not name or not brand or not disclosed:
            return 0

        # Find matching product in database
        product = self._find_matching_product(name, brand)

        if not product:
            # Create new product if not found
            product = Product(
                name=name,
                brand=brand,
                source_urls=[data.get("source_url")],
            )
            self.db.add(product)
            self.db.flush()  # Get product ID

        # Add allergen disclosures
        added = 0
        for allergen_data in disclosed:
            allergen_id = self._get_allergen_id(allergen_data)

            if not allergen_id:
                continue

            # Check if already exists
            existing = (
                self.db.query(DisclosedAllergen)
                .filter(
                    DisclosedAllergen.product_id == product.id,
                    DisclosedAllergen.allergen_id == allergen_id,
                )
                .first()
            )

            if not existing:
                disclosure = DisclosedAllergen(
                    product_id=product.id,
                    allergen_id=allergen_id,
                    disclosure_source=data.get("source", "retailer"),
                    source_url=data.get("source_url"),
                    verification_date=date.today(),
                )
                self.db.add(disclosure)
                added += 1

        return added

    def _find_matching_product(
        self,
        name: str,
        brand: str,
    ) -> Optional[Product]:
        """Find a matching product in the database."""
        # Try exact match first
        product = (
            self.db.query(Product)
            .filter(
                Product.name == name,
                Product.brand == brand,
            )
            .first()
        )

        if product:
            return product

        # Try fuzzy matching
        name_lower = name.lower()
        brand_lower = brand.lower()

        products = (
            self.db.query(Product)
            .filter(Product.brand.ilike(f"%{brand_lower}%"))
            .all()
        )

        for p in products:
            if name_lower in p.name.lower() or p.name.lower() in name_lower:
                return p

        return None

    def _get_allergen_id(self, allergen_data: Dict[str, Any]) -> Optional[int]:
        """Get allergen ID from allergen data."""
        # Try various keys
        for key in ["name", "inci", "matched_text"]:
            value = allergen_data.get(key)
            if value:
                value_lower = value.lower().strip()
                if value_lower in self._allergen_cache:
                    return self._allergen_cache[value_lower]

        return None

    def close(self) -> None:
        """Close database connection."""
        self.db.close()


def import_all_data():
    """Import all available scraped data."""
    importer = DataImporter()

    try:
        # Import Fragrantica data
        fragrantica_file = Path("data/raw/fragrantica_products.json")
        if fragrantica_file.exists():
            print("Importing Fragrantica data...")
            importer.import_fragrantica_data(fragrantica_file)

        # Import EU disclosure data
        disclosure_file = Path("data/raw/eu_allergen_disclosures.json")
        if disclosure_file.exists():
            print("\nImporting EU allergen disclosures...")
            importer.import_allergen_disclosures(disclosure_file)

        print("\nAll imports complete!")

    finally:
        importer.close()


if __name__ == "__main__":
    import_all_data()
