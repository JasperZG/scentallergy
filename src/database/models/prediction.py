"""Prediction model - Store all model predictions for analysis."""

from datetime import datetime
from typing import Optional, List, Any

from sqlalchemy import String, Text, Numeric, Boolean, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.connection import Base
from src.database.types import StringArray, IntegerArray, JSONType


class Prediction(Base):
    """
    Store all model predictions for analysis and comparison.

    Tracks predictions from rule-based, ML, and ensemble models
    with full explainability data.
    """

    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign Keys
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id"), nullable=False, index=True
    )
    allergen_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("allergens.id"), nullable=False, index=True
    )

    # Prediction Results
    predicted_presence: Mapped[Optional[bool]] = mapped_column(Boolean)
    confidence_score: Mapped[Optional[float]] = mapped_column(
        Numeric(4, 3)
    )  # 0.000 to 1.000
    confidence_level: Mapped[Optional[str]] = mapped_column(
        String(20)
    )  # 'high', 'medium', 'low'

    # Concentration Estimates
    predicted_concentration_min: Mapped[Optional[float]] = mapped_column(Numeric(5, 3))
    predicted_concentration_max: Mapped[Optional[float]] = mapped_column(Numeric(5, 3))

    # Model Information
    model_version: Mapped[Optional[str]] = mapped_column(String(50))
    prediction_method: Mapped[Optional[str]] = mapped_column(
        String(50), index=True
    )  # 'rule_based', 'random_forest', 'xgboost', 'neural_network', 'ensemble'

    # Explainability (SHAP values or feature weights)
    feature_importance: Mapped[Optional[Any]] = mapped_column(JSONType())

    # Evidence Tracking
    notes_matched: Mapped[Optional[List[str]]] = mapped_column(
        StringArray()
    )  # Which notes triggered prediction
    rules_fired: Mapped[Optional[List[int]]] = mapped_column(
        IntegerArray()
    )  # Which rule IDs fired

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product", back_populates="predictions")
    allergen = relationship("Allergen", back_populates="predictions")

    # Indexes
    __table_args__ = (
        Index(
            "idx_prediction_product_allergen_version",
            "product_id",
            "allergen_id",
            "model_version",
            unique=True,
        ),
        Index("idx_predictions_method", "prediction_method"),
    )

    def __repr__(self) -> str:
        return (
            f"<Prediction(product_id={self.product_id}, allergen_id={self.allergen_id}, "
            f"presence={self.predicted_presence}, confidence={self.confidence_score})>"
        )

    @property
    def is_positive_prediction(self) -> bool:
        """Check if this is a positive prediction (allergen likely present)."""
        if self.predicted_presence is not None:
            return self.predicted_presence
        return (self.confidence_score or 0) >= 0.5

    @property
    def has_concentration_estimate(self) -> bool:
        """Check if concentration range is available."""
        return (
            self.predicted_concentration_min is not None
            or self.predicted_concentration_max is not None
        )
