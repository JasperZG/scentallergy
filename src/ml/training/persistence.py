"""Model persistence for saving and loading trained models."""

import json
import pickle
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import torch


class ModelPersistence:
    """
    Handle saving and loading of trained ML models.

    Directory structure:
    data/models/
    ├── v1.0.0/
    │   ├── manifest.json          # Model metadata
    │   ├── feature_pipeline.pkl   # FeatureAggregator state
    │   ├── random_forest.pkl      # RF models dict
    │   ├── xgboost.pkl            # XGBoost models dict
    │   ├── neural_network.pt      # PyTorch model state
    │   └── ensemble_weights.json  # Ensemble configuration
    │
    └── latest.txt                 # Points to latest version
    """

    def __init__(self, base_path: str = "data/models"):
        """
        Initialize model persistence.

        Args:
            base_path: Base directory for model storage
        """
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def get_version_path(self, version: str) -> Path:
        """Get path for a specific version."""
        return self.base_path / version

    def get_latest_version(self) -> Optional[str]:
        """Get the latest model version."""
        latest_file = self.base_path / "latest.txt"
        if latest_file.exists():
            return latest_file.read_text().strip()
        return None

    def set_latest_version(self, version: str) -> None:
        """Set the latest version pointer."""
        latest_file = self.base_path / "latest.txt"
        latest_file.write_text(version)

    def list_versions(self) -> List[str]:
        """List all available model versions."""
        versions = []
        for path in self.base_path.iterdir():
            if path.is_dir() and (path / "manifest.json").exists():
                versions.append(path.name)
        return sorted(versions)

    def save_manifest(
        self,
        version: str,
        metrics: Dict[str, Any],
        config: Dict[str, Any],
        feature_names: List[str],
        allergen_names: List[str],
    ) -> None:
        """
        Save model manifest with metadata.

        Args:
            version: Model version string
            metrics: Evaluation metrics
            config: Training configuration
            feature_names: List of feature names
            allergen_names: List of allergen names
        """
        version_path = self.get_version_path(version)
        version_path.mkdir(parents=True, exist_ok=True)

        manifest = {
            "version": version,
            "created_at": datetime.now().isoformat(),
            "metrics": metrics,
            "config": config,
            "feature_names": feature_names,
            "allergen_names": allergen_names,
            "n_features": len(feature_names),
            "n_allergens": len(allergen_names),
        }

        manifest_path = version_path / "manifest.json"
        with open(manifest_path, "w") as f:
            json.dump(manifest, f, indent=2)

    def load_manifest(self, version: str) -> Dict[str, Any]:
        """Load model manifest."""
        version_path = self.get_version_path(version)
        manifest_path = version_path / "manifest.json"

        if not manifest_path.exists():
            raise FileNotFoundError(f"Manifest not found for version {version}")

        with open(manifest_path, "r") as f:
            return json.load(f)

    def save_feature_pipeline(self, version: str, aggregator: Any) -> None:
        """
        Save feature aggregator state.

        Args:
            version: Model version
            aggregator: FeatureAggregator instance
        """
        version_path = self.get_version_path(version)
        version_path.mkdir(parents=True, exist_ok=True)

        pipeline_path = version_path / "feature_pipeline.pkl"
        aggregator.save(str(pipeline_path))

    def load_feature_pipeline(
        self, version: str, rule_predictor: Optional[Any] = None
    ) -> Any:
        """
        Load feature aggregator.

        Args:
            version: Model version
            rule_predictor: Optional rule predictor for hybrid features

        Returns:
            FeatureAggregator instance
        """
        from src.ml.features.aggregator import FeatureAggregator

        version_path = self.get_version_path(version)
        pipeline_path = version_path / "feature_pipeline.pkl"

        if not pipeline_path.exists():
            raise FileNotFoundError(f"Feature pipeline not found for version {version}")

        return FeatureAggregator.load(str(pipeline_path), rule_predictor=rule_predictor)

    def save_sklearn_models(
        self, version: str, models: Dict[str, Any], model_type: str
    ) -> None:
        """
        Save scikit-learn compatible models (RF, XGBoost).

        Args:
            version: Model version
            models: Dictionary of allergen_idx -> model
            model_type: 'random_forest' or 'xgboost'
        """
        version_path = self.get_version_path(version)
        version_path.mkdir(parents=True, exist_ok=True)

        model_path = version_path / f"{model_type}.pkl"
        with open(model_path, "wb") as f:
            pickle.dump(models, f)

    def load_sklearn_models(self, version: str, model_type: str) -> Dict[str, Any]:
        """
        Load scikit-learn compatible models.

        Args:
            version: Model version
            model_type: 'random_forest' or 'xgboost'

        Returns:
            Dictionary of allergen_idx -> model
        """
        version_path = self.get_version_path(version)
        model_path = version_path / f"{model_type}.pkl"

        if not model_path.exists():
            raise FileNotFoundError(f"{model_type} models not found for version {version}")

        with open(model_path, "rb") as f:
            return pickle.load(f)

    def save_pytorch_model(
        self, version: str, model: torch.nn.Module, model_name: str = "neural_network"
    ) -> None:
        """
        Save PyTorch model state.

        Args:
            version: Model version
            model: PyTorch model
            model_name: Name for the model file
        """
        version_path = self.get_version_path(version)
        version_path.mkdir(parents=True, exist_ok=True)

        model_path = version_path / f"{model_name}.pt"
        torch.save(model.state_dict(), model_path)

    def load_pytorch_model(
        self, version: str, model_class: type, model_kwargs: Dict[str, Any], model_name: str = "neural_network"
    ) -> torch.nn.Module:
        """
        Load PyTorch model.

        Args:
            version: Model version
            model_class: Model class to instantiate
            model_kwargs: Arguments for model constructor
            model_name: Name of the model file

        Returns:
            Loaded PyTorch model
        """
        version_path = self.get_version_path(version)
        model_path = version_path / f"{model_name}.pt"

        if not model_path.exists():
            raise FileNotFoundError(f"PyTorch model not found for version {version}")

        model = model_class(**model_kwargs)
        model.load_state_dict(torch.load(model_path, weights_only=True))
        model.eval()
        return model

    def save_ensemble_weights(
        self, version: str, weights: Dict[str, float]
    ) -> None:
        """
        Save ensemble model weights.

        Args:
            version: Model version
            weights: Dictionary of model_name -> weight
        """
        version_path = self.get_version_path(version)
        version_path.mkdir(parents=True, exist_ok=True)

        weights_path = version_path / "ensemble_weights.json"
        with open(weights_path, "w") as f:
            json.dump(weights, f, indent=2)

    def load_ensemble_weights(self, version: str) -> Dict[str, float]:
        """Load ensemble weights."""
        version_path = self.get_version_path(version)
        weights_path = version_path / "ensemble_weights.json"

        if not weights_path.exists():
            raise FileNotFoundError(f"Ensemble weights not found for version {version}")

        with open(weights_path, "r") as f:
            return json.load(f)

    def save_all(
        self,
        version: str,
        feature_aggregator: Any,
        models: Dict[str, Any],
        ensemble_weights: Dict[str, float],
        metrics: Dict[str, Any],
        config: Dict[str, Any],
        feature_names: List[str],
        allergen_names: List[str],
        set_as_latest: bool = True,
    ) -> None:
        """
        Save all model components.

        Args:
            version: Model version
            feature_aggregator: FeatureAggregator instance
            models: Dict with 'random_forest', 'xgboost', 'neural_network' keys
            ensemble_weights: Ensemble weights
            metrics: Evaluation metrics
            config: Training configuration
            feature_names: Feature names
            allergen_names: Allergen names
            set_as_latest: Whether to set this as the latest version
        """
        # Save manifest
        self.save_manifest(version, metrics, config, feature_names, allergen_names)

        # Save feature pipeline
        self.save_feature_pipeline(version, feature_aggregator)

        # Save models
        if "random_forest" in models and models["random_forest"] is not None:
            self.save_sklearn_models(version, models["random_forest"], "random_forest")

        if "xgboost" in models and models["xgboost"] is not None:
            self.save_sklearn_models(version, models["xgboost"], "xgboost")

        if "neural_network" in models and models["neural_network"] is not None:
            self.save_pytorch_model(version, models["neural_network"])

        # Save ensemble weights
        self.save_ensemble_weights(version, ensemble_weights)

        # Set as latest
        if set_as_latest:
            self.set_latest_version(version)

    def version_exists(self, version: str) -> bool:
        """Check if a version exists."""
        version_path = self.get_version_path(version)
        return (version_path / "manifest.json").exists()
