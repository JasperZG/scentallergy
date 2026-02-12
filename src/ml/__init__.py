"""Machine Learning module for allergen prediction."""

from src.ml.features.aggregator import FeatureAggregator
from src.ml.features.extractors import (
    TemporalFeatureExtractor,
    ScentFamilyFeatureExtractor,
    ConcentrationFeatureExtractor,
    NoteFeatureExtractor,
    RuleHybridFeatureExtractor,
)
from src.ml.models.base import BaseAllergenModel
from src.ml.models.random_forest import RandomForestAllergenModel
from src.ml.models.xgboost_model import XGBoostAllergenModel
from src.ml.models.neural_network import NeuralNetworkAllergenModel
from src.ml.models.ensemble import EnsembleAllergenModel
from src.ml.training.data_loader import TrainingDataLoader
from src.ml.training.persistence import ModelPersistence
from src.ml.evaluation.evaluator import MLEvaluator

__all__ = [
    # Features
    "FeatureAggregator",
    "TemporalFeatureExtractor",
    "ScentFamilyFeatureExtractor",
    "ConcentrationFeatureExtractor",
    "NoteFeatureExtractor",
    "RuleHybridFeatureExtractor",
    # Models
    "BaseAllergenModel",
    "RandomForestAllergenModel",
    "XGBoostAllergenModel",
    "NeuralNetworkAllergenModel",
    "EnsembleAllergenModel",
    # Training
    "TrainingDataLoader",
    "ModelPersistence",
    # Evaluation
    "MLEvaluator",
]
