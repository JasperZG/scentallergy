"""Base class for feature extractors."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import pandas as pd


class FeatureExtractor(ABC):
    """Abstract base class for feature extractors."""

    def __init__(self, name: str):
        """
        Initialize feature extractor.

        Args:
            name: Identifier for this extractor (used in feature names)
        """
        self.name = name
        self._is_fitted = False

    @abstractmethod
    def fit(self, products: List[Any]) -> "FeatureExtractor":
        """
        Fit the extractor on training data.

        Args:
            products: List of Product objects or dicts

        Returns:
            self for chaining
        """
        pass

    @abstractmethod
    def transform(self, product: Any) -> Dict[str, Any]:
        """
        Extract features from a single product.

        Args:
            product: Product object or dict with product attributes

        Returns:
            Dictionary of feature_name -> feature_value
        """
        pass

    def fit_transform(self, products: List[Any]) -> List[Dict[str, Any]]:
        """
        Fit on products and transform all of them.

        Args:
            products: List of Product objects or dicts

        Returns:
            List of feature dictionaries
        """
        self.fit(products)
        return [self.transform(p) for p in products]

    @property
    def is_fitted(self) -> bool:
        """Check if extractor has been fitted."""
        return self._is_fitted

    def get_feature_names(self) -> List[str]:
        """
        Get list of feature names this extractor produces.

        Should be called after fit().
        """
        raise NotImplementedError("Subclass must implement get_feature_names()")

    def _get_product_attr(
        self, product: Any, attr: str, default: Any = None
    ) -> Any:
        """
        Safely get attribute from product (works with objects and dicts).

        Args:
            product: Product object or dict
            attr: Attribute name
            default: Default value if not found

        Returns:
            Attribute value or default
        """
        if isinstance(product, dict):
            return product.get(attr, default)
        return getattr(product, attr, default)
