"""Rule-based prediction engine for allergen inference.

Implements a three-layer inference system:
1. Direct note matching - Maps scent notes to known allergen sources
2. Scent family patterns - Uses aggregate patterns from scent families
3. Temporal adjustments - Accounts for IFRA restrictions and bans over time
"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any, Dict, List, Optional, Set, Tuple, Union

from sqlalchemy.orm import Session

from src.database.models.allergen import Allergen
from src.database.models.note_allergen_rule import NoteAllergenRule
from src.database.models.product import Product


def to_float(value: Union[float, Decimal, None]) -> float:
    """Convert Decimal or None to float."""
    if value is None:
        return 0.0
    return float(value)


@dataclass
class AllergenPrediction:
    """A single allergen prediction with confidence and reasoning."""

    allergen_id: int
    allergen_name: str
    inci_name: str
    probability: float
    confidence_level: str  # "high", "medium", "low"
    reasoning: List[str] = field(default_factory=list)
    contributing_notes: List[str] = field(default_factory=list)
    evidence_sources: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "allergen_id": self.allergen_id,
            "allergen_name": self.allergen_name,
            "inci_name": self.inci_name,
            "probability": round(self.probability, 3),
            "confidence_level": self.confidence_level,
            "reasoning": self.reasoning,
            "contributing_notes": self.contributing_notes,
            "evidence_sources": self.evidence_sources,
        }


@dataclass
class PredictionResult:
    """Complete prediction result for a product."""

    product_id: Optional[int]
    product_name: str
    brand: str
    predictions: List[AllergenPrediction]
    prediction_date: date = field(default_factory=date.today)
    model_version: str = "rule_based_v1"
    temporal_context: Optional[int] = None  # Release year if known

    def to_dict(self) -> Dict[str, Any]:
        return {
            "product_id": self.product_id,
            "product_name": self.product_name,
            "brand": self.brand,
            "predictions": [p.to_dict() for p in self.predictions],
            "prediction_date": self.prediction_date.isoformat(),
            "model_version": self.model_version,
            "temporal_context": self.temporal_context,
            "summary": self.get_summary(),
        }

    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics for the prediction."""
        high_prob = [p for p in self.predictions if p.probability >= 0.7]
        medium_prob = [p for p in self.predictions if 0.4 <= p.probability < 0.7]
        low_prob = [p for p in self.predictions if p.probability < 0.4]

        return {
            "total_predicted": len(self.predictions),
            "high_probability_count": len(high_prob),
            "medium_probability_count": len(medium_prob),
            "low_probability_count": len(low_prob),
            "high_probability_allergens": [p.allergen_name for p in high_prob],
        }


class RuleBasedPredictor:
    """
    Rule-based allergen prediction engine.

    Uses a knowledge base of note-to-allergen mappings combined with
    temporal awareness to predict likely allergens in fragrances.
    """

    # Scent family to typical allergen mappings
    SCENT_FAMILY_PATTERNS: Dict[str, Dict[str, float]] = {
        "citrus": {
            "Limonene": 0.95,
            "Citral": 0.75,
            "Linalool": 0.60,
            "Geraniol": 0.50,
            "Citronellol": 0.45,
        },
        "floral": {
            "Linalool": 0.85,
            "Geraniol": 0.80,
            "Citronellol": 0.75,
            "Benzyl Alcohol": 0.60,
            "Benzyl Salicylate": 0.55,
            "Eugenol": 0.45,
            "Farnesol": 0.40,
        },
        "oriental": {
            "Coumarin": 0.80,
            "Benzyl Benzoate": 0.70,
            "Eugenol": 0.65,
            "Isoeugenol": 0.55,
            "Cinnamal": 0.50,
            "Cinnamyl Alcohol": 0.45,
        },
        "woody": {
            "Coumarin": 0.70,
            "Alpha-Isomethyl Ionone": 0.65,
            "Linalool": 0.55,
            "Evernia Prunastri": 0.40,
            "Evernia Furfuracea": 0.35,
        },
        "chypre": {
            "Evernia Prunastri": 0.85,
            "Evernia Furfuracea": 0.70,
            "Coumarin": 0.65,
            "Linalool": 0.60,
            "Citronellol": 0.55,
            "Hexyl Cinnamal": 0.50,
        },
        "fougere": {
            "Coumarin": 0.90,
            "Linalool": 0.75,
            "Geraniol": 0.60,
            "Evernia Prunastri": 0.50,
            "Hexyl Cinnamal": 0.45,
        },
        "aquatic": {
            "Linalool": 0.55,
            "Limonene": 0.50,
            "Hydroxycitronellal": 0.45,
            "Alpha-Isomethyl Ionone": 0.40,
        },
        "gourmand": {
            "Coumarin": 0.85,
            "Benzyl Benzoate": 0.60,
            "Eugenol": 0.55,
            "Cinnamal": 0.50,
            "Benzyl Alcohol": 0.45,
        },
        "leather": {
            "Isoeugenol": 0.60,
            "Eugenol": 0.55,
            "Coumarin": 0.50,
            "Evernia Prunastri": 0.45,
        },
        "powdery": {
            "Coumarin": 0.75,
            "Alpha-Isomethyl Ionone": 0.70,
            "Hydroxycitronellal": 0.55,
            "Linalool": 0.50,
        },
        "spicy": {
            "Eugenol": 0.85,
            "Cinnamal": 0.75,
            "Cinnamyl Alcohol": 0.65,
            "Isoeugenol": 0.55,
            "Coumarin": 0.50,
        },
        "green": {
            "Linalool": 0.60,
            "Hexyl Cinnamal": 0.50,
            "Citral": 0.45,
            "Geraniol": 0.40,
        },
        "fresh": {
            "Linalool": 0.65,
            "Limonene": 0.60,
            "Citronellol": 0.50,
            "Geraniol": 0.45,
        },
        "aromatic": {
            "Linalool": 0.80,
            "Coumarin": 0.55,
            "Geraniol": 0.50,
            "Eugenol": 0.45,
        },
        "musk": {
            "Hydroxycitronellal": 0.50,
            "Alpha-Isomethyl Ionone": 0.45,
            "Linalool": 0.40,
        },
    }

    # IFRA restriction timeline
    # Note on temporal granularity: we only have release *year* for products,
    # not month/day. We use >= banned_year as a conservative choice: products
    # released in the ban year are treated as post-ban because formulations
    # would already have been adjusted in anticipation.
    IFRA_RESTRICTIONS: Dict[str, Dict[str, Any]] = {
        "HICC": {
            "common_name": "HICC",
            "inci_name": "HYDROXYISOHEXYL 3-CYCLOHEXENE CARBOXALDEHYDE",
            "banned_year": 2021,       # Effective August 31, 2021 (EU 2021/1902)
            "phase_out_start": 2017,
            "reason": "Sensitization concerns",
        },
        "Lilial": {
            "common_name": "Lilial",
            "inci_name": "BUTYLPHENYL METHYLPROPIONAL",
            "banned_year": 2022,       # Effective March 1, 2022 (EU 2022/135)
            "phase_out_start": 2019,
            "reason": "Reproductive toxicity concerns",
        },
        "Oakmoss": {
            "common_name": "Oakmoss",
            "inci_name": "EVERNIA PRUNASTRI EXTRACT",
            "restriction_year": 2010,  # 43rd IFRA Amendment, effective January 2010
            "max_concentration": 0.1,
            "reason": "Atranol and chloroatranol content",
        },
        "Treemoss": {
            "common_name": "Treemoss",
            "inci_name": "EVERNIA FURFURACEA EXTRACT",
            "restriction_year": 2010,  # 43rd IFRA Amendment, effective January 2010
            "max_concentration": 0.1,
            "reason": "Atranol and chloroatranol content",
        },
    }

    # Concentration type impact factors
    CONCENTRATION_FACTORS: Dict[str, float] = {
        "Parfum": 1.3,           # Higher concentration = more allergens
        "Eau de Parfum": 1.15,
        "Eau de Toilette": 1.0,  # Baseline
        "Eau de Cologne": 0.85,
        "Eau Fraiche": 0.70,
        "Body Mist": 0.60,
    }

    def __init__(self, db: Session):
        self.db = db
        self._allergen_cache: Dict[str, Allergen] = {}
        self._rule_cache: Dict[str, List[NoteAllergenRule]] = {}
        self._load_caches()

    def _load_caches(self) -> None:
        """Load allergens and rules into memory for fast access."""
        # Load allergens
        allergens = self.db.query(Allergen).all()
        for allergen in allergens:
            self._allergen_cache[allergen.common_name.lower()] = allergen
            self._allergen_cache[allergen.inci_name.lower()] = allergen

        # Load rules indexed by note
        rules = self.db.query(NoteAllergenRule).filter(
            NoteAllergenRule.is_active == True
        ).all()

        for rule in rules:
            note_lower = rule.note_name.lower()
            if note_lower not in self._rule_cache:
                self._rule_cache[note_lower] = []
            self._rule_cache[note_lower].append(rule)

    def predict_from_product(self, product: Product) -> PredictionResult:
        """
        Generate allergen predictions for a database product.

        Args:
            product: Product model instance

        Returns:
            PredictionResult with all predictions
        """
        all_notes = []
        if product.notes_top:
            all_notes.extend(product.notes_top)
        if product.notes_heart:
            all_notes.extend(product.notes_heart)
        if product.notes_base:
            all_notes.extend(product.notes_base)

        return self.predict(
            product_name=product.name,
            brand=product.brand,
            notes=all_notes,
            scent_family=product.scent_family,
            concentration_type=product.concentration_type,
            release_year=product.year_released,
            product_id=product.id,
        )

    def predict(
        self,
        product_name: str,
        brand: str,
        notes: List[str],
        scent_family: Optional[str] = None,
        concentration_type: Optional[str] = None,
        release_year: Optional[int] = None,
        product_id: Optional[int] = None,
    ) -> PredictionResult:
        """
        Generate allergen predictions based on product attributes.

        Implements three-layer inference:
        1. Direct note matching
        2. Scent family patterns
        3. Temporal adjustments

        Args:
            product_name: Name of the fragrance
            brand: Brand name
            notes: List of scent notes
            scent_family: Scent family category
            concentration_type: Concentration type (EDP, EDT, etc.)
            release_year: Year of release
            product_id: Database ID if available

        Returns:
            PredictionResult with all predictions
        """
        # Accumulate evidence for each allergen
        allergen_evidence: Dict[str, Dict[str, Any]] = {}

        # Layer 1: Direct note matching
        self._apply_note_rules(notes, release_year, allergen_evidence)

        # Layer 2: Scent family patterns
        if scent_family:
            self._apply_scent_family_patterns(scent_family, allergen_evidence)

        # Layer 3: Temporal adjustments
        if release_year:
            self._apply_temporal_adjustments(release_year, allergen_evidence)

        # Apply concentration factor
        if concentration_type:
            self._apply_concentration_factor(concentration_type, allergen_evidence)

        # Convert evidence to predictions
        predictions = self._generate_predictions(allergen_evidence)

        return PredictionResult(
            product_id=product_id,
            product_name=product_name,
            brand=brand,
            predictions=predictions,
            temporal_context=release_year,
        )

    def _apply_note_rules(
        self,
        notes: List[str],
        release_year: Optional[int],
        evidence: Dict[str, Dict[str, Any]],
    ) -> None:
        """Apply direct note-to-allergen mapping rules."""
        current_year = date.today().year

        for note in notes:
            note_lower = note.lower().strip()

            # Check for exact and partial matches
            matching_rules = []

            # Exact match
            if note_lower in self._rule_cache:
                matching_rules.extend(self._rule_cache[note_lower])

            # Partial match for compound notes
            for cached_note, rules in self._rule_cache.items():
                if cached_note in note_lower or note_lower in cached_note:
                    if cached_note != note_lower:  # Avoid duplicates
                        matching_rules.extend(rules)

            for rule in matching_rules:
                # Check temporal validity
                if release_year:
                    if rule.valid_from_year and release_year < rule.valid_from_year:
                        continue
                    if rule.valid_until_year and release_year > rule.valid_until_year:
                        continue

                allergen = self.db.query(Allergen).get(rule.allergen_id)
                if not allergen:
                    continue

                allergen_key = allergen.common_name

                if allergen_key not in evidence:
                    evidence[allergen_key] = {
                        "allergen": allergen,
                        "probabilities": [],
                        "reasoning": [],
                        "notes": [],
                        "sources": [],
                    }

                prob = to_float(rule.probability)
                evidence[allergen_key]["probabilities"].append(prob)
                evidence[allergen_key]["notes"].append(note)
                evidence[allergen_key]["reasoning"].append(
                    f"Note '{note}' maps to {allergen.common_name} "
                    f"({rule.rule_type}, {prob:.0%} probability)"
                )
                if rule.evidence_source:
                    evidence[allergen_key]["sources"].append(rule.evidence_source)

    def _apply_scent_family_patterns(
        self,
        scent_family: str,
        evidence: Dict[str, Dict[str, Any]],
    ) -> None:
        """Apply scent family aggregate patterns."""
        family_lower = scent_family.lower().strip()

        if family_lower not in self.SCENT_FAMILY_PATTERNS:
            return

        patterns = self.SCENT_FAMILY_PATTERNS[family_lower]

        for allergen_name, probability in patterns.items():
            allergen = self._get_allergen_by_name(allergen_name)
            if not allergen:
                continue

            allergen_key = allergen.common_name

            if allergen_key not in evidence:
                evidence[allergen_key] = {
                    "allergen": allergen,
                    "probabilities": [],
                    "reasoning": [],
                    "notes": [],
                    "sources": [],
                }

            # Weight scent family patterns lower than direct note matches
            weighted_prob = probability * 0.7
            evidence[allergen_key]["probabilities"].append(weighted_prob)
            evidence[allergen_key]["reasoning"].append(
                f"Scent family '{scent_family}' typically contains "
                f"{allergen.common_name} ({probability:.0%} base probability)"
            )
            evidence[allergen_key]["sources"].append("scent_family_pattern")

    def _apply_temporal_adjustments(
        self,
        release_year: int,
        evidence: Dict[str, Dict[str, Any]],
    ) -> None:
        """Apply temporal adjustments for IFRA restrictions and bans."""
        current_year = date.today().year

        for restriction_name, restriction in self.IFRA_RESTRICTIONS.items():
            allergen = self._get_allergen_by_name(restriction["common_name"])
            if not allergen:
                continue

            allergen_key = allergen.common_name

            # Check if allergen was banned
            if "banned_year" in restriction:
                banned_year = restriction["banned_year"]
                phase_out = restriction.get("phase_out_start", banned_year - 3)

                if release_year >= banned_year:
                    # Post-ban: very unlikely
                    if allergen_key in evidence:
                        # Severely reduce probability
                        evidence[allergen_key]["probabilities"] = [
                            p * 0.05 for p in evidence[allergen_key]["probabilities"]
                        ]
                        evidence[allergen_key]["reasoning"].append(
                            f"{allergen.common_name} banned in {banned_year} - "
                            f"unlikely in products released {release_year}"
                        )
                elif release_year >= phase_out:
                    # Phase-out period: reduced probability
                    if allergen_key in evidence:
                        reduction = 1.0 - ((release_year - phase_out) /
                                          (banned_year - phase_out)) * 0.7
                        evidence[allergen_key]["probabilities"] = [
                            p * reduction for p in evidence[allergen_key]["probabilities"]
                        ]
                        evidence[allergen_key]["reasoning"].append(
                            f"{allergen.common_name} in phase-out period ({phase_out}-{banned_year})"
                        )

            # Check if allergen was restricted
            elif "restriction_year" in restriction:
                restriction_year = restriction["restriction_year"]

                if release_year >= restriction_year:
                    # Post-restriction: reduced but still possible
                    if allergen_key in evidence:
                        evidence[allergen_key]["probabilities"] = [
                            p * 0.3 for p in evidence[allergen_key]["probabilities"]
                        ]
                        evidence[allergen_key]["reasoning"].append(
                            f"{allergen.common_name} restricted since {restriction_year} - "
                            f"reduced concentration expected"
                        )

    def _apply_concentration_factor(
        self,
        concentration_type: str,
        evidence: Dict[str, Dict[str, Any]],
    ) -> None:
        """Apply concentration type adjustment factor."""
        factor = self.CONCENTRATION_FACTORS.get(concentration_type, 1.0)

        if factor == 1.0:
            return

        for allergen_key, data in evidence.items():
            # Adjust probabilities based on concentration
            # Higher concentrations = more likely to have allergens above threshold
            data["probabilities"] = [
                min(1.0, p * factor) for p in data["probabilities"]
            ]

            if factor > 1.0:
                data["reasoning"].append(
                    f"Higher concentration ({concentration_type}) increases allergen likelihood"
                )
            else:
                data["reasoning"].append(
                    f"Lower concentration ({concentration_type}) reduces allergen likelihood"
                )

    def _generate_predictions(
        self,
        evidence: Dict[str, Dict[str, Any]],
    ) -> List[AllergenPrediction]:
        """Convert accumulated evidence into final predictions."""
        predictions = []

        for allergen_key, data in evidence.items():
            allergen = data["allergen"]
            probabilities = data["probabilities"]

            if not probabilities:
                continue

            # Combine probabilities using noisy-OR model
            # P(allergen) = 1 - product(1 - p_i)
            combined_prob = 1.0
            for p in probabilities:
                combined_prob *= (1.0 - p)
            final_probability = 1.0 - combined_prob

            # Determine confidence level
            if len(probabilities) >= 3 and final_probability >= 0.7:
                confidence = "high"
            elif len(probabilities) >= 2 and final_probability >= 0.5:
                confidence = "medium"
            else:
                confidence = "low"

            # Deduplicate sources
            unique_sources = list(set(data["sources"]))

            predictions.append(AllergenPrediction(
                allergen_id=allergen.id,
                allergen_name=allergen.common_name,
                inci_name=allergen.inci_name,
                probability=final_probability,
                confidence_level=confidence,
                reasoning=data["reasoning"],
                contributing_notes=list(set(data["notes"])),
                evidence_sources=unique_sources,
            ))

        # Sort by probability descending
        predictions.sort(key=lambda x: x.probability, reverse=True)

        return predictions

    def _get_allergen_by_name(self, name: str) -> Optional[Allergen]:
        """Get allergen by common name or INCI name."""
        name_lower = name.lower().strip()
        return self._allergen_cache.get(name_lower)

    def validate_against_disclosed(
        self,
        predictions: List[AllergenPrediction],
        disclosed_allergens: List[str],
        threshold: float = 0.5,
    ) -> Dict[str, Any]:
        """
        Validate predictions against actual disclosed allergens.

        Args:
            predictions: List of predictions
            disclosed_allergens: List of actually disclosed allergen names
            threshold: Probability threshold for considering a prediction positive

        Returns:
            Validation metrics
        """
        # Normalize disclosed allergens
        disclosed_set = set(d.lower().strip() for d in disclosed_allergens)

        # Get predicted allergens above threshold
        predicted_set = set(
            p.allergen_name.lower()
            for p in predictions
            if p.probability >= threshold
        )

        # Resolve disclosed allergens to IDs for unambiguous matching
        disclosed_ids: set[int] = set()
        disclosed_names: list[str] = []
        for d in disclosed_allergens:
            allergen = self._get_allergen_by_name(d)
            if allergen:
                disclosed_ids.add(allergen.id)
                disclosed_names.append(allergen.common_name)

        # Resolve predicted allergens to IDs
        predicted_ids: set[int] = set()
        predicted_names: dict[int, str] = {}
        for p in predictions:
            if p.probability >= threshold:
                predicted_ids.add(p.allergen_id)
                predicted_names[p.allergen_id] = p.allergen_name

        # Calculate metrics using allergen IDs (no name duplication issues)
        tp_ids = predicted_ids & disclosed_ids
        fp_ids = predicted_ids - disclosed_ids
        fn_ids = disclosed_ids - predicted_ids

        precision = (
            len(tp_ids) / len(predicted_ids)
            if predicted_ids else 0.0
        )
        recall = (
            len(tp_ids) / len(disclosed_ids)
            if disclosed_ids else 0.0
        )
        f1 = (
            2 * precision * recall / (precision + recall)
            if (precision + recall) > 0 else 0.0
        )

        return {
            "threshold": threshold,
            "true_positives": [predicted_names.get(i, str(i)) for i in tp_ids],
            "false_positives": [predicted_names.get(i, str(i)) for i in fp_ids],
            "false_negatives": [disclosed_names[list(disclosed_ids).index(i)] if i in disclosed_ids else str(i) for i in fn_ids],
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "f1_score": round(f1, 3),
            "predicted_count": len(predicted_ids),
            "disclosed_count": len(disclosed_ids),
        }
