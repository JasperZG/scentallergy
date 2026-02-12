"""Parser for extracting allergens from ingredient lists."""

import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Set


@dataclass
class DisclosedAllergen:
    """An allergen found in an ingredient list."""

    allergen_name: str
    inci_name: str
    matched_text: str
    position: int  # Position in ingredient list


class AllergenParser:
    """
    Parser for extracting the 26 EU-regulated allergens from ingredient lists.

    EU Regulation 1223/2009 requires disclosure of these allergens when present
    above threshold concentrations (0.001% for leave-on, 0.01% for rinse-off).

    Handles various formats:
    - INCI names in parentheses after "parfum"
    - Asterisk notation for allergens
    - All caps or mixed case
    """

    # The 26 EU-regulated allergens with common variations
    ALLERGEN_PATTERNS: Dict[str, List[str]] = {
        "amyl_cinnamal": [
            r"\bamyl\s*cinnamal\b",
            r"\balpha-amyl\s*cinnamaldehyde\b",
        ],
        "benzyl_alcohol": [
            r"\bbenzyl\s*alcohol\b",
            r"\balcool\s*benzylique\b",
        ],
        "cinnamyl_alcohol": [
            r"\bcinnamyl\s*alcohol\b",
            r"\bcinnamic\s*alcohol\b",
        ],
        "citral": [
            r"\bcitral\b",
            r"\bgeranial\b",
            r"\bneral\b",
        ],
        "eugenol": [
            r"\beugenol\b",
        ],
        "hydroxycitronellal": [
            r"\bhydroxycitronellal\b",
            r"\bhydroxy\s*citronellal\b",
        ],
        "isoeugenol": [
            r"\bisoeugenol\b",
            r"\biso\s*eugenol\b",
        ],
        "amylcinnamyl_alcohol": [
            r"\bamylcinnamyl\s*alcohol\b",
            r"\bamyl\s*cinnamyl\s*alcohol\b",
        ],
        "benzyl_salicylate": [
            r"\bbenzyl\s*salicylate\b",
        ],
        "cinnamal": [
            r"\bcinnamal\b",
            r"\bcinnamaldehyde\b",
            r"\bcinnamic\s*aldehyde\b",
        ],
        "coumarin": [
            r"\bcoumarin[e]?\b",
        ],
        "geraniol": [
            r"\bgeraniol\b",
        ],
        "hicc": [
            r"\bhydroxyisohexyl\s*3-cyclohexene\s*carboxaldehyde\b",
            r"\bhicc\b",
            r"\blyral\b",
        ],
        "anise_alcohol": [
            r"\banis[e]?\s*alcohol\b",
            r"\banisyl\s*alcohol\b",
            r"\bp-methoxybenzyl\s*alcohol\b",
        ],
        "benzyl_cinnamate": [
            r"\bbenzyl\s*cinnamate\b",
        ],
        "farnesol": [
            r"\bfarnesol\b",
        ],
        "lilial": [
            r"\blilial\b",
            r"\bbutylphenyl\s*methylpropional\b",
            r"\bbmhca\b",
        ],
        "linalool": [
            r"\blinalool\b",
            r"\blinalol\b",
        ],
        "benzyl_benzoate": [
            r"\bbenzyl\s*benzoate\b",
        ],
        "citronellol": [
            r"\bcitronellol\b",
        ],
        "hexyl_cinnamal": [
            r"\bhexyl\s*cinnamal\b",
            r"\bhexyl\s*cinnamic\s*aldehyde\b",
        ],
        "limonene": [
            r"\blimonene\b",
            r"\bd-limonene\b",
            r"\bl-limonene\b",
            r"\b\(\+\)-limonene\b",
            r"\b\(-\)-limonene\b",
        ],
        "methyl_2_octynoate": [
            r"\bmethyl\s*2-octynoate\b",
            r"\bmethyl\s*heptin[e]?\s*carbonate\b",
        ],
        "alpha_isomethyl_ionone": [
            r"\balpha-isomethyl\s*ionone\b",
            r"\bisomethyl\s*ionone\b",
            r"\balpha\s*isomethyl\s*ionone\b",
        ],
        "oakmoss": [
            r"\bevernia\s*prunastri\b",
            r"\boakmoss\b",
            r"\boak\s*moss\b",
        ],
        "treemoss": [
            r"\bevernia\s*furfuracea\b",
            r"\btreemoss\b",
            r"\btree\s*moss\b",
        ],
    }

    # Common INCI name mappings
    INCI_NAMES: Dict[str, str] = {
        "amyl_cinnamal": "AMYL CINNAMAL",
        "benzyl_alcohol": "BENZYL ALCOHOL",
        "cinnamyl_alcohol": "CINNAMYL ALCOHOL",
        "citral": "CITRAL",
        "eugenol": "EUGENOL",
        "hydroxycitronellal": "HYDROXYCITRONELLAL",
        "isoeugenol": "ISOEUGENOL",
        "amylcinnamyl_alcohol": "AMYLCINNAMYL ALCOHOL",
        "benzyl_salicylate": "BENZYL SALICYLATE",
        "cinnamal": "CINNAMAL",
        "coumarin": "COUMARIN",
        "geraniol": "GERANIOL",
        "hicc": "HYDROXYISOHEXYL 3-CYCLOHEXENE CARBOXALDEHYDE",
        "anise_alcohol": "ANISE ALCOHOL",
        "benzyl_cinnamate": "BENZYL CINNAMATE",
        "farnesol": "FARNESOL",
        "lilial": "BUTYLPHENYL METHYLPROPIONAL",
        "linalool": "LINALOOL",
        "benzyl_benzoate": "BENZYL BENZOATE",
        "citronellol": "CITRONELLOL",
        "hexyl_cinnamal": "HEXYL CINNAMAL",
        "limonene": "LIMONENE",
        "methyl_2_octynoate": "METHYL 2-OCTYNOATE",
        "alpha_isomethyl_ionone": "ALPHA-ISOMETHYL IONONE",
        "oakmoss": "EVERNIA PRUNASTRI EXTRACT",
        "treemoss": "EVERNIA FURFURACEA EXTRACT",
    }

    def __init__(self):
        """Compile regex patterns for faster matching."""
        self._compiled_patterns: Dict[str, List[re.Pattern]] = {}

        for allergen_id, patterns in self.ALLERGEN_PATTERNS.items():
            self._compiled_patterns[allergen_id] = [
                re.compile(pattern, re.IGNORECASE)
                for pattern in patterns
            ]

    def parse_ingredient_list(
        self,
        text: str,
    ) -> List[DisclosedAllergen]:
        """
        Parse an ingredient list and extract disclosed allergens.

        Args:
            text: Raw ingredient list text

        Returns:
            List of DisclosedAllergen objects
        """
        if not text:
            return []

        found_allergens: List[DisclosedAllergen] = []
        found_ids: Set[str] = set()

        # Normalize text
        normalized = self._normalize_text(text)

        # Search for each allergen
        for allergen_id, patterns in self._compiled_patterns.items():
            if allergen_id in found_ids:
                continue

            for pattern in patterns:
                match = pattern.search(normalized)
                if match:
                    found_allergens.append(
                        DisclosedAllergen(
                            allergen_name=allergen_id.replace("_", " ").title(),
                            inci_name=self.INCI_NAMES[allergen_id],
                            matched_text=match.group(),
                            position=match.start(),
                        )
                    )
                    found_ids.add(allergen_id)
                    break

        # Sort by position in ingredient list
        found_allergens.sort(key=lambda x: x.position)

        return found_allergens

    def extract_allergen_section(self, text: str) -> Optional[str]:
        """
        Extract the allergen section from ingredient text.

        Many ingredient lists have allergens listed after "parfum" or
        in a separate section marked with asterisks.
        """
        # Look for common patterns
        patterns = [
            # After "parfum" or "fragrance"
            r"(?:parfum|fragrance)\s*[,\(]\s*([^)]+)",
            # Asterisk notation
            r"\*\s*(.+?)(?:\*\*|$)",
            # After "may contain" or "peut contenir"
            r"(?:may\s+contain|peut\s+contenir)[:\s]+(.+?)(?:\.|$)",
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)

        return None

    def get_allergen_ids(self, text: str) -> List[str]:
        """
        Get list of allergen IDs found in text.

        Returns standardized allergen IDs matching database.
        """
        disclosed = self.parse_ingredient_list(text)
        return [
            d.allergen_name.lower().replace(" ", "_")
            for d in disclosed
        ]

    def _normalize_text(self, text: str) -> str:
        """Normalize ingredient list text for matching."""
        # Replace common separators with spaces
        text = re.sub(r"[,;/\n\r]+", " ", text)

        # Remove asterisks and other markers
        text = re.sub(r"[*†‡]+", "", text)

        # Normalize whitespace
        text = re.sub(r"\s+", " ", text)

        return text.strip()

    def validate_allergens(
        self,
        predicted: List[str],
        disclosed: List[str],
    ) -> Dict[str, List[str]]:
        """
        Compare predicted allergens against disclosed allergens.

        Returns:
            Dictionary with true_positives, false_positives, false_negatives
        """
        predicted_set = set(predicted)
        disclosed_set = set(disclosed)

        return {
            "true_positives": list(predicted_set & disclosed_set),
            "false_positives": list(predicted_set - disclosed_set),
            "false_negatives": list(disclosed_set - predicted_set),
        }


def test_parser():
    """Test the allergen parser with sample ingredient lists."""
    parser = AllergenParser()

    # Sample ingredient list from EU product
    sample = """
    ALCOHOL DENAT., AQUA/WATER, PARFUM/FRAGRANCE, LIMONENE,
    LINALOOL, COUMARIN, CITRONELLOL, GERANIOL, ALPHA-ISOMETHYL IONONE,
    BENZYL SALICYLATE, BENZYL BENZOATE, CITRAL, EUGENOL, FARNESOL,
    HEXYL CINNAMAL, HYDROXYCITRONELLAL, ISOEUGENOL, BENZYL ALCOHOL
    """

    allergens = parser.parse_ingredient_list(sample)

    print(f"Found {len(allergens)} allergens:")
    for a in allergens:
        print(f"  - {a.allergen_name}: {a.matched_text}")


if __name__ == "__main__":
    test_parser()
