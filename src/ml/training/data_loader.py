"""Training data loader for ML pipeline."""

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.utils.class_weight import compute_class_weight
from sqlalchemy.orm import Session

from src.database.models.allergen import Allergen
from src.database.models.disclosed_allergen import DisclosedAllergen
from src.database.models.product import Product
from src.ml.features.aggregator import FeatureAggregator


class TrainingDataLoader:
    """
    Load and prepare training data for ML models.

    Handles:
    - Loading products with disclosed allergen data (ground truth)
    - Feature extraction via FeatureAggregator
    - Train/validation/test splits with stratification
    - Class weight computation for imbalanced allergens
    """

    # The 26 EU allergen IDs and names (must match database)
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

    def __init__(
        self,
        db: Session,
        feature_aggregator: Optional[FeatureAggregator] = None,
        test_size: float = 0.15,
        val_size: float = 0.15,
        random_state: int = 42,
    ):
        """
        Initialize training data loader.

        Args:
            db: SQLAlchemy database session
            feature_aggregator: Optional pre-configured aggregator
            test_size: Fraction for test set
            val_size: Fraction for validation set
            random_state: Random seed for reproducibility
        """
        self.db = db
        self.feature_aggregator = feature_aggregator or FeatureAggregator()
        self.test_size = test_size
        self.val_size = val_size
        self.random_state = random_state

        # Will be populated by load_data()
        self.allergen_id_map: Dict[str, int] = {}
        self.allergen_name_map: Dict[int, str] = {}
        self.products: List[Product] = []

    def load_allergen_mapping(self) -> None:
        """Load allergen ID to name mapping from database."""
        allergens = self.db.query(Allergen).all()
        self.allergen_id_map = {a.common_name: a.id for a in allergens}
        self.allergen_name_map = {a.id: a.common_name for a in allergens}

    def load_products_with_disclosures(
        self, limit: Optional[int] = None
    ) -> List[Product]:
        """
        Load products that have disclosed allergen data.

        Args:
            limit: Optional limit on number of products

        Returns:
            List of Product objects with disclosures
        """
        query = (
            self.db.query(Product)
            .join(DisclosedAllergen)
            .distinct()
            .order_by(Product.id)
        )

        if limit:
            query = query.limit(limit)

        self.products = query.all()
        return self.products

    def get_disclosed_allergens(self, product_id: int) -> set:
        """
        Get set of disclosed allergen IDs for a product.

        Args:
            product_id: Product ID

        Returns:
            Set of allergen IDs disclosed for this product
        """
        disclosures = (
            self.db.query(DisclosedAllergen)
            .filter(DisclosedAllergen.product_id == product_id)
            .all()
        )
        return {d.allergen_id for d in disclosures}

    def create_label_matrix(self, products: List[Product]) -> np.ndarray:
        """
        Create multi-label target matrix Y.

        Args:
            products: List of products

        Returns:
            Binary matrix of shape (n_products, 26) where Y[i,j]=1
            means product i contains allergen j
        """
        n_products = len(products)
        n_allergens = len(self.ALLERGEN_NAMES)

        Y = np.zeros((n_products, n_allergens), dtype=np.int32)

        for i, product in enumerate(products):
            disclosed_ids = self.get_disclosed_allergens(product.id)

            for j, allergen_name in enumerate(self.ALLERGEN_NAMES):
                allergen_id = self.allergen_id_map.get(allergen_name)
                if allergen_id and allergen_id in disclosed_ids:
                    Y[i, j] = 1

        return Y

    def prepare_data(
        self, limit: Optional[int] = None
    ) -> Tuple[pd.DataFrame, np.ndarray, List[int]]:
        """
        Load and prepare all training data.

        Args:
            limit: Optional limit on products

        Returns:
            Tuple of (X feature matrix, Y label matrix, product_ids)
        """
        # Load allergen mapping
        self.load_allergen_mapping()

        # Load products with disclosures
        products = self.load_products_with_disclosures(limit=limit)

        if len(products) == 0:
            raise ValueError("No products with disclosed allergens found")

        # Extract features
        X = self.feature_aggregator.fit_transform(products)

        # Create labels
        Y = self.create_label_matrix(products)

        # Get product IDs
        product_ids = [p.id for p in products]

        return X, Y, product_ids

    def split_data(
        self,
        X: pd.DataFrame,
        Y: np.ndarray,
        product_ids: List[int],
    ) -> Dict[str, Any]:
        """
        Split data into train/validation/test sets.

        Uses stratified split based on era (vintage/transitional/modern)
        to ensure temporal diversity in all splits.

        Args:
            X: Feature matrix
            Y: Label matrix
            product_ids: Product IDs

        Returns:
            Dictionary with train/val/test X, Y, and product_ids
        """
        # Create era labels for stratification
        # Era is determined by decade feature
        era_labels = []
        for i in range(len(X)):
            decade = X.iloc[i].get("decade", 2010)
            if decade < 2000:
                era_labels.append("vintage")
            elif decade < 2010:
                era_labels.append("transitional")
            else:
                era_labels.append("modern")

        era_labels = np.array(era_labels)

        # First split: train+val vs test
        test_ratio = self.test_size
        X_trainval, X_test, Y_trainval, Y_test, ids_trainval, ids_test, era_trainval, _ = (
            train_test_split(
                X,
                Y,
                product_ids,
                era_labels,
                test_size=test_ratio,
                random_state=self.random_state,
                stratify=era_labels,
            )
        )

        # Second split: train vs val
        val_ratio = self.val_size / (1 - self.test_size)
        X_train, X_val, Y_train, Y_val, ids_train, ids_val = train_test_split(
            X_trainval,
            Y_trainval,
            ids_trainval,
            test_size=val_ratio,
            random_state=self.random_state,
            stratify=era_trainval,
        )

        return {
            "X_train": X_train.reset_index(drop=True),
            "X_val": X_val.reset_index(drop=True),
            "X_test": X_test.reset_index(drop=True),
            "Y_train": Y_train,
            "Y_val": Y_val,
            "Y_test": Y_test,
            "ids_train": ids_train,
            "ids_val": ids_val,
            "ids_test": ids_test,
        }

    def compute_class_weights(self, Y_train: np.ndarray) -> Dict[int, Dict[int, float]]:
        """
        Compute class weights for each allergen to handle imbalance.

        Args:
            Y_train: Training labels (n_samples, 26)

        Returns:
            Dictionary mapping allergen index to class weight dict
        """
        weights = {}

        for j in range(Y_train.shape[1]):
            y_j = Y_train[:, j]

            # Only compute if both classes present
            if len(np.unique(y_j)) > 1:
                class_weight = compute_class_weight(
                    "balanced", classes=np.array([0, 1]), y=y_j
                )
                weights[j] = {0: class_weight[0], 1: class_weight[1]}
            else:
                # Default weights if only one class
                weights[j] = {0: 1.0, 1: 1.0}

        return weights

    def get_allergen_prevalence(self, Y: np.ndarray) -> Dict[str, float]:
        """
        Calculate prevalence (%) of each allergen in the dataset.

        Args:
            Y: Label matrix

        Returns:
            Dictionary of allergen_name -> prevalence percentage
        """
        n_samples = Y.shape[0]
        prevalence = {}

        for j, allergen_name in enumerate(self.ALLERGEN_NAMES):
            count = Y[:, j].sum()
            prevalence[allergen_name] = (count / n_samples) * 100

        return prevalence

    def load_all(
        self, limit: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Convenience method to load and split all data.

        Args:
            limit: Optional limit on products

        Returns:
            Dictionary with all data splits, class weights, and metadata
        """
        X, Y, product_ids = self.prepare_data(limit=limit)
        splits = self.split_data(X, Y, product_ids)
        class_weights = self.compute_class_weights(splits["Y_train"])
        prevalence = self.get_allergen_prevalence(Y)

        return {
            **splits,
            "class_weights": class_weights,
            "prevalence": prevalence,
            "feature_names": self.feature_aggregator.feature_names,
            "allergen_names": self.ALLERGEN_NAMES,
            "n_features": self.feature_aggregator.num_features,
            "n_allergens": len(self.ALLERGEN_NAMES),
            "n_total": len(product_ids),
        }


def create_synthetic_training_data(n_samples: int = 100) -> Dict[str, Any]:
    """
    Create synthetic training data for testing when no real data available.

    This generates fake products with realistic note distributions
    and corresponding allergen labels based on known chemistry.

    Args:
        n_samples: Number of synthetic samples

    Returns:
        Dictionary with synthetic products and labels
    """
    import random

    random.seed(42)
    np.random.seed(42)

    # Common notes grouped by category
    note_pools = {
        "citrus": ["bergamot", "lemon", "orange", "grapefruit", "lime", "mandarin"],
        "floral": ["rose", "jasmine", "ylang-ylang", "iris", "violet", "lily"],
        "woody": ["sandalwood", "cedar", "vetiver", "oud", "patchouli"],
        "spicy": ["cinnamon", "clove", "pepper", "cardamom", "ginger"],
        "aromatic": ["lavender", "rosemary", "basil", "thyme"],
        "sweet": ["vanilla", "tonka", "benzoin", "caramel"],
    }

    scent_families = ["floral", "oriental", "woody", "fresh", "chypre", "fougere", "aromatic"]
    concentration_types = ["Parfum", "Eau de Parfum", "Eau de Toilette", "Eau de Cologne"]

    products = []

    for i in range(n_samples):
        # Random year (weighted toward modern)
        year = random.choices(
            [random.randint(1970, 1999), random.randint(2000, 2009), random.randint(2010, 2024)],
            weights=[0.2, 0.3, 0.5],
        )[0]

        # Random scent family
        family = random.choice(scent_families)

        # Generate notes based on family
        notes_top = random.sample(note_pools["citrus"], k=random.randint(1, 3))
        notes_heart = random.sample(note_pools["floral"] + note_pools["aromatic"], k=random.randint(2, 4))
        notes_base = random.sample(note_pools["woody"] + note_pools["sweet"], k=random.randint(2, 3))

        products.append({
            "id": i + 1,
            "name": f"Synthetic Perfume {i+1}",
            "brand": f"Brand {random.randint(1, 20)}",
            "year_released": year,
            "scent_family": family,
            "concentration_type": random.choice(concentration_types),
            "notes_top": notes_top,
            "notes_heart": notes_heart,
            "notes_base": notes_base,
        })

    # Generate labels based on note chemistry
    allergen_names = TrainingDataLoader.ALLERGEN_NAMES
    n_allergens = len(allergen_names)

    # Simple rule-based label generation
    note_to_allergen = {
        "bergamot": ["Limonene", "Linalool"],
        "lemon": ["Limonene", "Citral"],
        "orange": ["Limonene"],
        "lavender": ["Linalool"],
        "rose": ["Geraniol", "Citronellol"],
        "jasmine": ["Benzyl alcohol", "Linalool", "Benzyl benzoate"],
        "ylang-ylang": ["Linalool", "Geraniol", "Benzyl benzoate"],
        "cinnamon": ["Cinnamal", "Eugenol"],
        "clove": ["Eugenol"],
        "vanilla": ["Coumarin"],
        "tonka": ["Coumarin"],
    }

    Y = np.zeros((n_samples, n_allergens), dtype=np.int32)

    for i, product in enumerate(products):
        all_notes = product["notes_top"] + product["notes_heart"] + product["notes_base"]

        for note in all_notes:
            if note in note_to_allergen:
                for allergen in note_to_allergen[note]:
                    if allergen in allergen_names:
                        j = allergen_names.index(allergen)
                        # Add with some probability
                        if random.random() < 0.8:
                            Y[i, j] = 1

    return {
        "products": products,
        "labels": Y,
        "allergen_names": allergen_names,
    }
