"""Database package - SQLAlchemy models and connection."""

from src.database.connection import Base, engine, get_db, SessionLocal
from src.database.models.allergen import Allergen
from src.database.models.product import Product
from src.database.models.disclosed_allergen import DisclosedAllergen
from src.database.models.note_allergen_rule import NoteAllergenRule
from src.database.models.fragrance_material import FragranceMaterial
from src.database.models.scent_family_pattern import ScentFamilyPattern
from src.database.models.prediction import Prediction
from src.database.models.user import UserProfile, ReactionLog, UserFeedback
from src.database.models.regulatory import RegulatoryEvent, CrossReactivity

__all__ = [
    "Base",
    "engine",
    "get_db",
    "SessionLocal",
    "Allergen",
    "Product",
    "DisclosedAllergen",
    "NoteAllergenRule",
    "FragranceMaterial",
    "ScentFamilyPattern",
    "Prediction",
    "UserProfile",
    "ReactionLog",
    "UserFeedback",
    "RegulatoryEvent",
    "CrossReactivity",
]
