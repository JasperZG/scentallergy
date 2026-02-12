"""ScentFamilyPattern model - Aggregated formulation patterns by family and era."""

from datetime import datetime
from typing import Optional, List

from sqlalchemy import String, Text, Numeric, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.connection import Base
from src.database.types import StringArray


class ScentFamilyPattern(Base):
    """
    Aggregated formulation patterns by scent family and era.

    Captures typical allergen probability distributions for combinations
    like "chypre + pre_2000" or "fresh + post_2010".
    """

    __tablename__ = "scent_family_patterns"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Pattern Definition
    scent_family: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # floral, oriental, woody, fresh, chypre, fougere
    era: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # 'pre_2000', '2000_2010', 'post_2010'
    allergen_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("allergens.id"), nullable=False
    )

    # Pattern Data
    typical_probability: Mapped[Optional[float]] = mapped_column(Numeric(3, 2))
    evidence_count: Mapped[Optional[int]] = mapped_column(
        Integer
    )  # How many products support this pattern
    typical_materials: Mapped[Optional[List[str]]] = mapped_column(StringArray())

    # Additional Notes
    notes: Mapped[Optional[str]] = mapped_column(Text)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    allergen = relationship("Allergen", back_populates="scent_patterns")

    # Unique constraint
    __table_args__ = (
        Index(
            "idx_pattern_family_era_allergen",
            "scent_family",
            "era",
            "allergen_id",
            unique=True,
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<ScentFamilyPattern(family='{self.scent_family}', "
            f"era='{self.era}', allergen_id={self.allergen_id}, prob={self.typical_probability})>"
        )
