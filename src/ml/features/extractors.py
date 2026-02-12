"""Feature extractors for ML pipeline."""

from collections import Counter
from datetime import datetime
from typing import Any, Dict, List, Optional, Set

from src.ml.features.base import FeatureExtractor
from src.prediction.note_normalizer import NoteNormalizer


class TemporalFeatureExtractor(FeatureExtractor):
    """Extract temporal features based on product release year."""

    # IFRA restriction timeline
    OAKMOSS_RESTRICTION_YEAR = 2001
    HICC_BAN_YEAR = 2021
    LILIAL_BAN_YEAR = 2022

    def __init__(self):
        super().__init__("temporal")
        self._current_year = datetime.now().year

    def fit(self, products: List[Any]) -> "TemporalFeatureExtractor":
        """No fitting needed for temporal features."""
        self._is_fitted = True
        return self

    def transform(self, product: Any) -> Dict[str, Any]:
        """
        Extract temporal features from product.

        Features:
        - year_released: Raw year value
        - decade: Decade (1990, 2000, 2010, 2020)
        - is_vintage: 1 if year < 2000
        - is_modern: 1 if year >= 2010
        - is_transitional: 1 if 2000 <= year < 2010
        - years_since_release: Current year - release year
        - era_pre_oakmoss_restriction: 1 if year < 2001
        - era_post_hicc_ban: 1 if year >= 2021
        - era_post_lilial_ban: 1 if year >= 2022
        """
        year = self._get_product_attr(product, "year_released")

        # Default to 2020 if no year
        if year is None:
            year = 2020

        decade = (year // 10) * 10

        return {
            "year_released": year,
            "decade": decade,
            "is_vintage": int(year < 2000),
            "is_modern": int(year >= 2010),
            "is_transitional": int(2000 <= year < 2010),
            "years_since_release": self._current_year - year,
            "era_pre_oakmoss_restriction": int(year < self.OAKMOSS_RESTRICTION_YEAR),
            "era_post_oakmoss_restriction": int(year >= self.OAKMOSS_RESTRICTION_YEAR),
            "era_post_hicc_ban": int(year >= self.HICC_BAN_YEAR),
            "era_post_lilial_ban": int(year >= self.LILIAL_BAN_YEAR),
        }

    def get_feature_names(self) -> List[str]:
        return [
            "year_released",
            "decade",
            "is_vintage",
            "is_modern",
            "is_transitional",
            "years_since_release",
            "era_pre_oakmoss_restriction",
            "era_post_oakmoss_restriction",
            "era_post_hicc_ban",
            "era_post_lilial_ban",
        ]


class ScentFamilyFeatureExtractor(FeatureExtractor):
    """Extract one-hot encoded scent family features."""

    SCENT_FAMILIES = [
        "floral",
        "oriental",
        "woody",
        "fresh",
        "chypre",
        "fougere",
        "gourmand",
        "aquatic",
        "aromatic",
        "citrus",
        "leather",
        "powdery",
        "spicy",
        "green",
        "musk",
    ]

    def __init__(self):
        super().__init__("scent_family")

    def fit(self, products: List[Any]) -> "ScentFamilyFeatureExtractor":
        """No fitting needed for scent family features."""
        self._is_fitted = True
        return self

    def transform(self, product: Any) -> Dict[str, Any]:
        """
        Extract scent family features.

        Features:
        - family_{name}: 1 if product belongs to this family, 0 otherwise
        """
        family = self._get_product_attr(product, "scent_family")
        if family:
            family = family.lower().strip()

        features = {}
        for f in self.SCENT_FAMILIES:
            features[f"family_{f}"] = int(family == f if family else False)

        return features

    def get_feature_names(self) -> List[str]:
        return [f"family_{f}" for f in self.SCENT_FAMILIES]


class ConcentrationFeatureExtractor(FeatureExtractor):
    """Extract concentration type features."""

    CONCENTRATION_STRENGTH = {
        "parfum": 4,
        "extrait": 4,
        "extrait de parfum": 4,
        "eau de parfum": 3,
        "edp": 3,
        "eau de toilette": 2,
        "edt": 2,
        "eau de cologne": 1,
        "edc": 1,
        "cologne": 1,
        "eau fraiche": 0,
        "body mist": 0,
    }

    CONCENTRATION_TYPES = ["parfum", "edp", "edt", "edc", "eau_fraiche"]

    def __init__(self):
        super().__init__("concentration")

    def fit(self, products: List[Any]) -> "ConcentrationFeatureExtractor":
        """No fitting needed for concentration features."""
        self._is_fitted = True
        return self

    def transform(self, product: Any) -> Dict[str, Any]:
        """
        Extract concentration features.

        Features:
        - concentration_strength: 0-4 numeric strength
        - is_parfum, is_edp, is_edt, is_edc, is_eau_fraiche: one-hot
        """
        conc_type = self._get_product_attr(product, "concentration_type")

        # Normalize concentration type
        strength = 2  # Default to EDT strength
        normalized = None

        if conc_type:
            conc_lower = conc_type.lower().strip()
            strength = self.CONCENTRATION_STRENGTH.get(conc_lower, 2)

            # Map to normalized type
            if conc_lower in ("parfum", "extrait", "extrait de parfum"):
                normalized = "parfum"
            elif conc_lower in ("eau de parfum", "edp"):
                normalized = "edp"
            elif conc_lower in ("eau de toilette", "edt"):
                normalized = "edt"
            elif conc_lower in ("eau de cologne", "edc", "cologne"):
                normalized = "edc"
            elif conc_lower in ("eau fraiche", "body mist"):
                normalized = "eau_fraiche"

        features = {"concentration_strength": strength}

        for ct in self.CONCENTRATION_TYPES:
            features[f"is_{ct}"] = int(normalized == ct if normalized else False)

        return features

    def get_feature_names(self) -> List[str]:
        return ["concentration_strength"] + [f"is_{ct}" for ct in self.CONCENTRATION_TYPES]


class NoteFeatureExtractor(FeatureExtractor):
    """Extract multi-hot encoded note features."""

    def __init__(self, vocab_size: int = 500, position_vocab_size: int = 100):
        """
        Initialize note feature extractor.

        Args:
            vocab_size: Number of top notes to include in vocabulary
            position_vocab_size: Number of top notes for position-specific features
        """
        super().__init__("notes")
        self.vocab_size = vocab_size
        self.position_vocab_size = position_vocab_size
        self.vocabulary: List[str] = []
        self.normalizer = NoteNormalizer()

    def fit(self, products: List[Any]) -> "NoteFeatureExtractor":
        """
        Build note vocabulary from training products.

        Args:
            products: List of Product objects or dicts
        """
        note_counts: Counter = Counter()

        for product in products:
            notes_top = self._get_product_attr(product, "notes_top") or []
            notes_heart = self._get_product_attr(product, "notes_heart") or []
            notes_base = self._get_product_attr(product, "notes_base") or []

            all_notes = notes_top + notes_heart + notes_base

            # Normalize notes
            for note in all_notes:
                normalized = self.normalizer.normalize(note)
                note_counts[normalized] += 1

        # Build vocabulary from most common notes
        self.vocabulary = [
            note for note, _ in note_counts.most_common(self.vocab_size)
        ]

        self._is_fitted = True
        return self

    def transform(self, product: Any) -> Dict[str, Any]:
        """
        Extract note features.

        Features:
        - note_{name}: 1 if note present (for top vocab_size notes)
        - note_top_{name}: 1 if in top notes (for top position_vocab_size)
        - note_heart_{name}: 1 if in heart notes
        - note_base_{name}: 1 if in base notes
        - num_top_notes, num_heart_notes, num_base_notes, total_notes, unique_notes
        - category_{cat}: count of notes in each category
        """
        if not self._is_fitted:
            raise RuntimeError("NoteFeatureExtractor must be fitted before transform")

        notes_top = self._get_product_attr(product, "notes_top") or []
        notes_heart = self._get_product_attr(product, "notes_heart") or []
        notes_base = self._get_product_attr(product, "notes_base") or []

        # Normalize all notes
        top_normalized = {self.normalizer.normalize(n) for n in notes_top}
        heart_normalized = {self.normalizer.normalize(n) for n in notes_heart}
        base_normalized = {self.normalizer.normalize(n) for n in notes_base}
        all_normalized = top_normalized | heart_normalized | base_normalized

        features: Dict[str, Any] = {}

        # Multi-hot for all notes in vocabulary
        for note in self.vocabulary:
            features[f"note_{note}"] = int(note in all_normalized)

        # Position-specific multi-hot for top notes
        position_vocab = self.vocabulary[: self.position_vocab_size]
        for note in position_vocab:
            features[f"note_top_{note}"] = int(note in top_normalized)
            features[f"note_heart_{note}"] = int(note in heart_normalized)
            features[f"note_base_{note}"] = int(note in base_normalized)

        # Count features
        features["num_top_notes"] = len(notes_top)
        features["num_heart_notes"] = len(notes_heart)
        features["num_base_notes"] = len(notes_base)
        features["total_notes"] = len(notes_top) + len(notes_heart) + len(notes_base)
        features["unique_notes"] = len(all_normalized)

        # Category distribution
        categories = self.normalizer.NOTE_CATEGORIES
        for category in categories:
            count = sum(
                1
                for note in all_normalized
                if self.normalizer.get_category(note) == category
            )
            features[f"category_{category}"] = count

        return features

    def get_feature_names(self) -> List[str]:
        if not self._is_fitted:
            raise RuntimeError("NoteFeatureExtractor must be fitted first")

        names = []

        # All notes in vocabulary
        names.extend([f"note_{note}" for note in self.vocabulary])

        # Position-specific
        position_vocab = self.vocabulary[: self.position_vocab_size]
        for note in position_vocab:
            names.extend(
                [f"note_top_{note}", f"note_heart_{note}", f"note_base_{note}"]
            )

        # Counts
        names.extend(
            [
                "num_top_notes",
                "num_heart_notes",
                "num_base_notes",
                "total_notes",
                "unique_notes",
            ]
        )

        # Categories
        categories = self.normalizer.NOTE_CATEGORIES
        names.extend([f"category_{cat}" for cat in categories])

        return names


class RuleHybridFeatureExtractor(FeatureExtractor):
    """Extract rule-based prediction probabilities as features."""

    # The 26 EU allergens
    ALLERGEN_NAMES = [
        "Amyl cinnamal",
        "Benzyl alcohol",
        "Cinnamyl alcohol",
        "Citral",
        "Eugenol",
        "Hydroxycitronellal",
        "Isoeugenol",
        "Amylcinnamyl alcohol",
        "Benzyl salicylate",
        "Cinnamal",
        "Coumarin",
        "Geraniol",
        "HICC",
        "Anise alcohol",
        "Benzyl cinnamate",
        "Farnesol",
        "Lilial",
        "Linalool",
        "Benzyl benzoate",
        "Citronellol",
        "Hexyl cinnamal",
        "Limonene",
        "Methyl 2-octynoate",
        "Alpha-isomethyl ionone",
        "Oakmoss extract",
        "Treemoss extract",
    ]

    def __init__(self, rule_predictor: Optional[Any] = None):
        """
        Initialize rule hybrid feature extractor.

        Args:
            rule_predictor: Optional RuleBasedPredictor instance.
                          If None, features will be zeros.
        """
        super().__init__("rule_hybrid")
        self.rule_predictor = rule_predictor

    def fit(self, products: List[Any]) -> "RuleHybridFeatureExtractor":
        """No fitting needed for rule hybrid features."""
        self._is_fitted = True
        return self

    def transform(self, product: Any) -> Dict[str, Any]:
        """
        Extract rule-based prediction probabilities as features.

        Features:
        - rule_prob_{allergen_name}: Probability from rule engine (0-1)
        - rule_evidence_{allergen_name}: Number of evidence sources
        """
        features: Dict[str, Any] = {}

        # Default to zero probabilities if no predictor
        if self.rule_predictor is None:
            for allergen in self.ALLERGEN_NAMES:
                safe_name = allergen.lower().replace(" ", "_").replace("-", "_")
                features[f"rule_prob_{safe_name}"] = 0.0
                features[f"rule_evidence_{safe_name}"] = 0
            return features

        # Get prediction from rule engine
        try:
            # Extract product attributes for prediction
            name = self._get_product_attr(product, "name", "Unknown")
            brand = self._get_product_attr(product, "brand", "Unknown")
            notes_top = self._get_product_attr(product, "notes_top") or []
            notes_heart = self._get_product_attr(product, "notes_heart") or []
            notes_base = self._get_product_attr(product, "notes_base") or []
            scent_family = self._get_product_attr(product, "scent_family")
            concentration_type = self._get_product_attr(product, "concentration_type")
            year_released = self._get_product_attr(product, "year_released")

            result = self.rule_predictor.predict(
                product_name=name,
                brand=brand,
                notes_top=notes_top,
                notes_heart=notes_heart,
                notes_base=notes_base,
                scent_family=scent_family,
                concentration_type=concentration_type,
                release_year=year_released,
            )

            # Extract probabilities and evidence counts
            prediction_map = {p.allergen_name: p for p in result.predictions}

            for allergen in self.ALLERGEN_NAMES:
                safe_name = allergen.lower().replace(" ", "_").replace("-", "_")
                pred = prediction_map.get(allergen)

                if pred:
                    features[f"rule_prob_{safe_name}"] = pred.probability
                    features[f"rule_evidence_{safe_name}"] = len(pred.evidence_sources)
                else:
                    features[f"rule_prob_{safe_name}"] = 0.0
                    features[f"rule_evidence_{safe_name}"] = 0

        except Exception:
            # Fall back to zeros on any error
            for allergen in self.ALLERGEN_NAMES:
                safe_name = allergen.lower().replace(" ", "_").replace("-", "_")
                features[f"rule_prob_{safe_name}"] = 0.0
                features[f"rule_evidence_{safe_name}"] = 0

        return features

    def get_feature_names(self) -> List[str]:
        names = []
        for allergen in self.ALLERGEN_NAMES:
            safe_name = allergen.lower().replace(" ", "_").replace("-", "_")
            names.append(f"rule_prob_{safe_name}")
            names.append(f"rule_evidence_{safe_name}")
        return names
