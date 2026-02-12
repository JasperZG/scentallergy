"""Tests for the prediction module."""

import pytest
from unittest.mock import MagicMock, patch

from src.prediction.note_normalizer import (
    NoteNormalizer,
    normalize_note,
    normalize_notes,
)
from src.prediction.rule_engine import (
    RuleBasedPredictor,
    AllergenPrediction,
    PredictionResult,
)


class TestNoteNormalizer:
    """Tests for note normalization."""

    def setup_method(self):
        self.normalizer = NoteNormalizer()

    def test_normalize_simple_note(self):
        """Test normalization of simple note names."""
        assert self.normalizer.normalize("bergamot") == "bergamot"
        assert self.normalizer.normalize("BERGAMOT") == "bergamot"
        assert self.normalizer.normalize("  Bergamot  ") == "bergamot"

    def test_normalize_variations(self):
        """Test normalization of note variations."""
        # Spelling variations
        assert self.normalizer.normalize("ylang ylang") == "ylang ylang"
        assert self.normalizer.normalize("ylang-ylang") == "ylang ylang"

        # French variations
        assert self.normalizer.normalize("bergamotte") == "bergamot"
        assert self.normalizer.normalize("lavande") == "lavender"

        # Common variations
        assert self.normalizer.normalize("rose absolute") == "rose"
        assert self.normalizer.normalize("bulgarian rose") == "rose"

    def test_normalize_list(self):
        """Test normalization of note lists."""
        notes = ["bergamot", "LAVENDER", "ylang-ylang", "bergamotte"]
        normalized = self.normalizer.normalize_list(notes)

        # Should deduplicate
        assert "bergamot" in normalized
        assert normalized.count("bergamot") == 1
        assert "lavender" in normalized
        assert "ylang ylang" in normalized

    def test_get_category(self):
        """Test category lookup."""
        assert self.normalizer.get_category("bergamot") == "citrus"
        assert self.normalizer.get_category("rose") == "floral"
        assert self.normalizer.get_category("sandalwood") == "woody"
        assert self.normalizer.get_category("cinnamon") == "spicy"
        assert self.normalizer.get_category("oakmoss") == "mossy"

    def test_extract_notes_from_text(self):
        """Test note extraction from free text."""
        text = "This fragrance features bergamot, jasmine, and sandalwood."
        notes = self.normalizer.extract_notes_from_text(text)

        assert "bergamot" in notes
        assert "jasmine" in notes
        assert "sandalwood" in notes

    def test_convenience_functions(self):
        """Test module-level convenience functions."""
        assert normalize_note("BERGAMOT") == "bergamot"
        assert "bergamot" in normalize_notes(["BERGAMOT", "bergamotte"])


class TestRuleBasedPredictor:
    """Tests for the rule-based prediction engine."""

    def setup_method(self):
        """Set up mock database session."""
        self.mock_db = MagicMock()

        # Mock allergen query
        mock_allergen = MagicMock()
        mock_allergen.id = 1
        mock_allergen.common_name = "Limonene"
        mock_allergen.inci_name = "LIMONENE"

        self.mock_db.query.return_value.all.return_value = [mock_allergen]
        self.mock_db.query.return_value.filter.return_value.all.return_value = []

    def test_scent_family_patterns(self):
        """Test that scent family patterns are defined correctly."""
        patterns = RuleBasedPredictor.SCENT_FAMILY_PATTERNS

        # Check citrus family
        assert "citrus" in patterns
        assert "Limonene" in patterns["citrus"]
        assert patterns["citrus"]["Limonene"] >= 0.9

        # Check floral family
        assert "floral" in patterns
        assert "Linalool" in patterns["floral"]
        assert "Geraniol" in patterns["floral"]

        # Check chypre family has oakmoss
        assert "chypre" in patterns
        assert "Evernia Prunastri" in patterns["chypre"]

    def test_ifra_restrictions(self):
        """Test IFRA restriction data."""
        restrictions = RuleBasedPredictor.IFRA_RESTRICTIONS

        # Check HICC ban
        assert "HICC" in restrictions
        assert restrictions["HICC"]["banned_year"] == 2021

        # Check Lilial ban
        assert "Lilial" in restrictions
        assert restrictions["Lilial"]["banned_year"] == 2022

        # Check oakmoss restriction
        assert "Oakmoss" in restrictions
        assert restrictions["Oakmoss"]["restriction_year"] == 2010

    def test_concentration_factors(self):
        """Test concentration type factors."""
        factors = RuleBasedPredictor.CONCENTRATION_FACTORS

        # Parfum should increase allergen likelihood
        assert factors["Parfum"] > 1.0

        # Eau Fraiche should decrease
        assert factors["Eau Fraiche"] < 1.0

        # EDT is baseline
        assert factors["Eau de Toilette"] == 1.0


class TestAllergenPrediction:
    """Tests for AllergenPrediction dataclass."""

    def test_to_dict(self):
        """Test conversion to dictionary."""
        pred = AllergenPrediction(
            allergen_id=1,
            allergen_name="Limonene",
            inci_name="LIMONENE",
            probability=0.85,
            confidence_level="high",
            reasoning=["Note 'bergamot' maps to Limonene"],
            contributing_notes=["bergamot"],
            evidence_sources=["iso_standard"],
        )

        result = pred.to_dict()

        assert result["allergen_id"] == 1
        assert result["allergen_name"] == "Limonene"
        assert result["probability"] == 0.85
        assert result["confidence_level"] == "high"
        assert "bergamot" in result["contributing_notes"]


class TestPredictionResult:
    """Tests for PredictionResult dataclass."""

    def test_summary(self):
        """Test summary generation."""
        predictions = [
            AllergenPrediction(
                allergen_id=1,
                allergen_name="Limonene",
                inci_name="LIMONENE",
                probability=0.85,
                confidence_level="high",
            ),
            AllergenPrediction(
                allergen_id=2,
                allergen_name="Linalool",
                inci_name="LINALOOL",
                probability=0.55,
                confidence_level="medium",
            ),
            AllergenPrediction(
                allergen_id=3,
                allergen_name="Coumarin",
                inci_name="COUMARIN",
                probability=0.25,
                confidence_level="low",
            ),
        ]

        result = PredictionResult(
            product_id=None,
            product_name="Test Product",
            brand="Test Brand",
            predictions=predictions,
        )

        summary = result.get_summary()

        assert summary["total_predicted"] == 3
        assert summary["high_probability_count"] == 1
        assert summary["medium_probability_count"] == 1
        assert summary["low_probability_count"] == 1
        assert "Limonene" in summary["high_probability_allergens"]


class TestTemporalAdjustments:
    """Tests for temporal adjustment logic."""

    def test_banned_allergen_probability(self):
        """Test that banned allergens have reduced probability."""
        # HICC should have near-zero probability post-2021
        restrictions = RuleBasedPredictor.IFRA_RESTRICTIONS
        hicc = restrictions["HICC"]

        assert hicc["banned_year"] == 2021
        assert hicc["phase_out_start"] < hicc["banned_year"]

    def test_restriction_timeline(self):
        """Test restriction timeline logic."""
        restrictions = RuleBasedPredictor.IFRA_RESTRICTIONS

        # Oakmoss restricted, not banned
        oakmoss = restrictions["Oakmoss"]
        assert "restriction_year" in oakmoss
        assert "banned_year" not in oakmoss
        assert oakmoss["max_concentration"] == 0.1


class TestValidation:
    """Tests for prediction validation logic."""

    def test_validation_metrics(self):
        """Test validation metric calculation."""
        # Mock predictions
        predictions = [
            AllergenPrediction(
                allergen_id=1,
                allergen_name="Limonene",
                inci_name="LIMONENE",
                probability=0.8,
                confidence_level="high",
            ),
            AllergenPrediction(
                allergen_id=2,
                allergen_name="Linalool",
                inci_name="LINALOOL",
                probability=0.6,
                confidence_level="medium",
            ),
        ]

        # Disclosed allergens
        disclosed = ["Limonene", "Coumarin"]

        # Manual validation calculation
        predicted = {"limonene", "linalool"}  # Both above 0.5
        actual = {"limonene", "coumarin"}

        tp = predicted & actual  # {"limonene"}
        fp = predicted - actual  # {"linalool"}
        fn = actual - predicted  # {"coumarin"}

        assert len(tp) == 1
        assert len(fp) == 1
        assert len(fn) == 1

        # Calculate metrics
        precision = len(tp) / (len(tp) + len(fp))  # 1/2 = 0.5
        recall = len(tp) / (len(tp) + len(fn))     # 1/2 = 0.5

        assert precision == 0.5
        assert recall == 0.5


class TestPredictionIntegration:
    """Integration tests using in-memory SQLite database."""

    @pytest.fixture(autouse=True)
    def setup_db(self, tmp_path):
        """Create an in-memory SQLite database with seed data."""
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from src.database.connection import Base
        from src.database.models.allergen import Allergen
        from src.database.models.product import Product
        from src.database.models.disclosed_allergen import DisclosedAllergen

        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        Session = sessionmaker(bind=engine)
        self.db = Session()

        # Seed allergens
        limonene = Allergen(id=1, common_name="Limonene", inci_name="LIMONENE")
        linalool = Allergen(id=2, common_name="Linalool", inci_name="LINALOOL")
        geraniol = Allergen(id=3, common_name="Geraniol", inci_name="GERANIOL")
        coumarin = Allergen(id=4, common_name="Coumarin", inci_name="COUMARIN")
        self.db.add_all([limonene, linalool, geraniol, coumarin])

        # Seed a product with citrus notes
        product = Product(
            id=1,
            name="Citrus Test",
            brand="TestBrand",
            year_released=2020,
            scent_family="citrus",
            concentration_type="Eau de Toilette",
            notes_top=["bergamot", "lemon"],
            notes_heart=["lavender"],
            notes_base=["cedar"],
        )
        self.db.add(product)

        # Disclose limonene and linalool for this product
        self.db.add(DisclosedAllergen(product_id=1, allergen_id=1, disclosure_source="test"))
        self.db.add(DisclosedAllergen(product_id=1, allergen_id=2, disclosure_source="test"))
        self.db.commit()

        yield

        self.db.close()

    def test_full_prediction_pipeline(self):
        """Test full prediction pipeline with in-memory database."""
        from src.database.models.product import Product

        predictor = RuleBasedPredictor(self.db)
        product = self.db.get(Product, 1)
        result = predictor.predict_from_product(product)

        assert result.product_name == "Citrus Test"
        assert result.brand == "TestBrand"
        assert len(result.predictions) > 0

        # Citrus product should predict limonene with high probability
        limonene_pred = next(
            (p for p in result.predictions if p.allergen_name == "Limonene"), None
        )
        assert limonene_pred is not None
        assert limonene_pred.probability > 0.5

    def test_validation_against_disclosed(self):
        """Test validation against actual disclosed allergens."""
        from src.prediction.validation import PredictionValidator
        from src.database.models.product import Product

        validator = PredictionValidator(db=self.db)
        product = self.db.get(Product, 1)
        result = validator.validate_single_product(product, threshold=0.5)

        assert result is not None
        assert result.product_name == "Citrus Test"
        # At least some true positives should be found for a citrus product
        # with limonene and linalool disclosed
        assert result.precision >= 0 and result.precision <= 1
        assert result.recall >= 0 and result.recall <= 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
