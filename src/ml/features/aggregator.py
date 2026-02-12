"""Feature aggregator that combines all extractors."""

import pickle
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from src.ml.features.base import FeatureExtractor
from src.ml.features.extractors import (
    ConcentrationFeatureExtractor,
    NoteFeatureExtractor,
    RuleHybridFeatureExtractor,
    ScentFamilyFeatureExtractor,
    TemporalFeatureExtractor,
)


class FeatureAggregator:
    """
    Combines multiple feature extractors into a single feature pipeline.

    Handles fitting, transformation, and persistence of the feature pipeline.
    """

    def __init__(
        self,
        note_vocab_size: int = 500,
        note_position_vocab_size: int = 100,
        rule_predictor: Optional[Any] = None,
    ):
        """
        Initialize feature aggregator with all extractors.

        Args:
            note_vocab_size: Size of note vocabulary
            note_position_vocab_size: Size of position-specific note vocabulary
            rule_predictor: Optional RuleBasedPredictor for hybrid features
        """
        self.extractors: List[FeatureExtractor] = [
            TemporalFeatureExtractor(),
            ScentFamilyFeatureExtractor(),
            ConcentrationFeatureExtractor(),
            NoteFeatureExtractor(
                vocab_size=note_vocab_size,
                position_vocab_size=note_position_vocab_size,
            ),
            RuleHybridFeatureExtractor(rule_predictor=rule_predictor),
        ]

        self._is_fitted = False
        self._feature_names: List[str] = []

    def fit(self, products: List[Any]) -> "FeatureAggregator":
        """
        Fit all extractors on training data.

        Args:
            products: List of Product objects or dicts

        Returns:
            self for chaining
        """
        for extractor in self.extractors:
            extractor.fit(products)

        # Collect all feature names
        self._feature_names = []
        for extractor in self.extractors:
            self._feature_names.extend(extractor.get_feature_names())

        self._is_fitted = True
        return self

    def transform(self, product: Any) -> Dict[str, Any]:
        """
        Transform a single product into features.

        Args:
            product: Product object or dict

        Returns:
            Dictionary of feature_name -> value
        """
        if not self._is_fitted:
            raise RuntimeError("FeatureAggregator must be fitted before transform")

        features: Dict[str, Any] = {}

        for extractor in self.extractors:
            extractor_features = extractor.transform(product)
            features.update(extractor_features)

        return features

    def transform_many(self, products: List[Any]) -> pd.DataFrame:
        """
        Transform multiple products into a feature DataFrame.

        Args:
            products: List of Product objects or dicts

        Returns:
            DataFrame with one row per product, columns are features
        """
        if not self._is_fitted:
            raise RuntimeError("FeatureAggregator must be fitted before transform")

        rows = []
        for product in products:
            features = self.transform(product)
            rows.append(features)

        df = pd.DataFrame(rows)

        # Ensure consistent column order
        df = df.reindex(columns=self._feature_names, fill_value=0)

        return df

    def fit_transform(self, products: List[Any]) -> pd.DataFrame:
        """
        Fit extractors and transform products in one step.

        Args:
            products: List of Product objects or dicts

        Returns:
            DataFrame with features
        """
        self.fit(products)
        return self.transform_many(products)

    @property
    def is_fitted(self) -> bool:
        """Check if aggregator has been fitted."""
        return self._is_fitted

    @property
    def feature_names(self) -> List[str]:
        """Get list of all feature names."""
        if not self._is_fitted:
            raise RuntimeError("FeatureAggregator must be fitted first")
        return self._feature_names.copy()

    @property
    def num_features(self) -> int:
        """Get total number of features."""
        if not self._is_fitted:
            raise RuntimeError("FeatureAggregator must be fitted first")
        return len(self._feature_names)

    def save(self, path: str) -> None:
        """
        Save the fitted feature pipeline to disk.

        Args:
            path: Path to save file (should end in .pkl)
        """
        if not self._is_fitted:
            raise RuntimeError("Cannot save unfitted FeatureAggregator")

        save_path = Path(path)
        save_path.parent.mkdir(parents=True, exist_ok=True)

        # We need to save the state of all extractors
        state = {
            "feature_names": self._feature_names,
            "extractors_state": [],
        }

        for extractor in self.extractors:
            extractor_state = {
                "name": extractor.name,
                "class": extractor.__class__.__name__,
            }

            # Save NoteFeatureExtractor vocabulary
            if isinstance(extractor, NoteFeatureExtractor):
                extractor_state["vocabulary"] = extractor.vocabulary
                extractor_state["vocab_size"] = extractor.vocab_size
                extractor_state["position_vocab_size"] = extractor.position_vocab_size

            state["extractors_state"].append(extractor_state)

        with open(save_path, "wb") as f:
            pickle.dump(state, f)

    @classmethod
    def load(
        cls, path: str, rule_predictor: Optional[Any] = None
    ) -> "FeatureAggregator":
        """
        Load a fitted feature pipeline from disk.

        Args:
            path: Path to saved file
            rule_predictor: Optional RuleBasedPredictor for hybrid features

        Returns:
            Loaded FeatureAggregator instance
        """
        with open(path, "rb") as f:
            state = pickle.load(f)

        # Reconstruct extractors
        aggregator = cls.__new__(cls)
        aggregator.extractors = []
        aggregator._feature_names = state["feature_names"]
        aggregator._is_fitted = True

        for extractor_state in state["extractors_state"]:
            class_name = extractor_state["class"]

            if class_name == "TemporalFeatureExtractor":
                extractor = TemporalFeatureExtractor()
                extractor._is_fitted = True

            elif class_name == "ScentFamilyFeatureExtractor":
                extractor = ScentFamilyFeatureExtractor()
                extractor._is_fitted = True

            elif class_name == "ConcentrationFeatureExtractor":
                extractor = ConcentrationFeatureExtractor()
                extractor._is_fitted = True

            elif class_name == "NoteFeatureExtractor":
                extractor = NoteFeatureExtractor(
                    vocab_size=extractor_state["vocab_size"],
                    position_vocab_size=extractor_state["position_vocab_size"],
                )
                extractor.vocabulary = extractor_state["vocabulary"]
                extractor._is_fitted = True

            elif class_name == "RuleHybridFeatureExtractor":
                extractor = RuleHybridFeatureExtractor(rule_predictor=rule_predictor)
                extractor._is_fitted = True

            else:
                raise ValueError(f"Unknown extractor class: {class_name}")

            aggregator.extractors.append(extractor)

        return aggregator

    def get_extractor(self, name: str) -> Optional[FeatureExtractor]:
        """
        Get a specific extractor by name.

        Args:
            name: Extractor name (temporal, scent_family, etc.)

        Returns:
            The extractor or None if not found
        """
        for extractor in self.extractors:
            if extractor.name == name:
                return extractor
        return None
