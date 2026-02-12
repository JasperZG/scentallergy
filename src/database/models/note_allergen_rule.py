"""NoteAllergenRule model - Knowledge base mapping notes to allergens."""

from datetime import datetime
from typing import Optional, List

from sqlalchemy import String, Text, Numeric, Integer, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.connection import Base
from src.database.types import StringArray


class NoteAllergenRule(Base):
    """
    Knowledge base connecting scent descriptors to chemical compounds.

    These rules are based on documented chemistry (ISO standards, GC-MS analysis,
    essential oil composition), NOT guesswork.

    Example: bergamot → limonene (85-98% probability, based on ISO essential oil standards)
    """

    __tablename__ = "note_allergen_rules"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Rule Definition
    note_name: Mapped[str] = mapped_column(
        String(100), nullable=False, index=True
    )  # 'bergamot', 'oakmoss', 'lavender'
    allergen_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("allergens.id"), nullable=False, index=True
    )

    # Probability and Confidence
    probability: Mapped[float] = mapped_column(
        Numeric(3, 2), nullable=False
    )  # 0.00 to 1.00
    confidence_level: Mapped[Optional[str]] = mapped_column(
        String(20)
    )  # 'high', 'medium', 'low'

    # Rule Type
    rule_type: Mapped[Optional[str]] = mapped_column(
        String(50)
    )  # 'direct', 'scent_family', 'temporal'

    # Evidence Source (CRITICAL for credibility)
    evidence_source: Mapped[Optional[str]] = mapped_column(
        Text
    )  # ISO standard, publication, IFRA guideline

    # Applicability Constraints
    applicable_concentration_types: Mapped[Optional[List[str]]] = mapped_column(
        StringArray()
    )  # NULL = all types

    # Temporal Validity (for handling IFRA restrictions and bans)
    valid_from_year: Mapped[Optional[int]] = mapped_column(Integer)
    valid_until_year: Mapped[Optional[int]] = mapped_column(Integer)

    # Active flag
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Additional Notes
    notes: Mapped[Optional[str]] = mapped_column(Text)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    allergen = relationship("Allergen", back_populates="note_rules")

    # Indexes
    __table_args__ = (
        Index("idx_rules_note_allergen", "note_name", "allergen_id"),
    )

    def __repr__(self) -> str:
        return (
            f"<NoteAllergenRule(note='{self.note_name}', "
            f"allergen_id={self.allergen_id}, prob={self.probability})>"
        )

    def is_valid_for_year(self, year: int) -> bool:
        """Check if this rule is valid for a given product year."""
        if self.valid_from_year and year < self.valid_from_year:
            return False
        if self.valid_until_year and year > self.valid_until_year:
            return False
        return True

    def applies_to_concentration(self, concentration_type: Optional[str]) -> bool:
        """Check if this rule applies to a given concentration type."""
        if not self.applicable_concentration_types:
            return True  # NULL means applies to all
        if not concentration_type:
            return True  # Unknown concentration, apply rule
        return concentration_type in self.applicable_concentration_types
