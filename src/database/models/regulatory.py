"""Regulatory models - IFRA restrictions and cross-reactivity."""

from datetime import datetime, date
from typing import Optional, List

from sqlalchemy import String, Text, Numeric, Integer, Date, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column

from src.database.connection import Base
from src.database.types import IntegerArray


class RegulatoryEvent(Base):
    """
    Regulatory timeline tracking IFRA amendments and EU regulations.

    Critical for temporal awareness in predictions - formulations
    changed dramatically after certain restrictions.
    """

    __tablename__ = "regulatory_events"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Event Information
    event_date: Mapped[date] = mapped_column(Date, nullable=False)
    event_type: Mapped[Optional[str]] = mapped_column(
        String(50)
    )  # 'restriction', 'ban', 'disclosure_requirement'

    # Affected Allergens
    affected_allergen_ids: Mapped[Optional[List[int]]] = mapped_column(IntegerArray())

    # Concentration Limits
    previous_limit: Mapped[Optional[float]] = mapped_column(Numeric(6, 4))
    new_limit: Mapped[Optional[float]] = mapped_column(Numeric(6, 4))

    # Description
    description: Mapped[Optional[str]] = mapped_column(Text)
    source_document: Mapped[Optional[str]] = mapped_column(Text)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return (
            f"<RegulatoryEvent(id={self.id}, date={self.event_date}, "
            f"type='{self.event_type}')>"
        )

    @property
    def is_ban(self) -> bool:
        return self.event_type == "ban"

    @property
    def is_restriction(self) -> bool:
        return self.event_type == "restriction"


class CrossReactivity(Base):
    """
    Cross-reactivity relationships between allergens.

    Some allergens trigger reactions in people sensitive to
    structurally similar allergens. Based on clinical literature.
    """

    __tablename__ = "cross_reactivity"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Allergen Pair
    allergen_a_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("allergens.id"), nullable=False
    )
    allergen_b_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("allergens.id"), nullable=False
    )

    # Cross-reactivity Probability
    reactivity_probability: Mapped[Optional[float]] = mapped_column(
        Numeric(3, 2)
    )  # Probability A sensitivity triggers B

    # Evidence
    evidence_source: Mapped[Optional[str]] = mapped_column(Text)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Unique constraint
    __table_args__ = (
        Index(
            "idx_cross_reactivity_allergens",
            "allergen_a_id",
            "allergen_b_id",
            unique=True,
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<CrossReactivity(a={self.allergen_a_id}, b={self.allergen_b_id}, "
            f"prob={self.reactivity_probability})>"
        )
