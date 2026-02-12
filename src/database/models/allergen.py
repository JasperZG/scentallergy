"""Allergen model - The 26 EU-regulated fragrance allergens."""

from datetime import datetime
from typing import Optional, List

from sqlalchemy import String, Text, Numeric, Integer, Date, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.connection import Base
from src.database.types import StringArray


class Allergen(Base):
    """
    Comprehensive profiles for all 26 EU-regulated fragrance allergens.

    These allergens must be disclosed on EU product labels when present
    above threshold concentrations (0.001% for leave-on, 0.01% for rinse-off).
    """

    __tablename__ = "allergens"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Identification
    common_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    inci_name: Mapped[str] = mapped_column(String(150), nullable=False)
    cas_number: Mapped[Optional[str]] = mapped_column(String(20), unique=True)

    # Chemical Properties
    molecular_formula: Mapped[Optional[str]] = mapped_column(String(50))
    molecular_weight: Mapped[Optional[float]] = mapped_column(Numeric(10, 4))
    smiles: Mapped[Optional[str]] = mapped_column(Text)  # Chemical structure notation

    # Scent Information
    scent_profile: Mapped[Optional[List[str]]] = mapped_column(StringArray())
    natural_sources: Mapped[Optional[List[str]]] = mapped_column(StringArray())

    # Concentration Data
    typical_concentration_min: Mapped[Optional[float]] = mapped_column(Numeric(5, 3))
    typical_concentration_max: Mapped[Optional[float]] = mapped_column(Numeric(5, 3))

    # Clinical Data
    sensitization_rate: Mapped[Optional[float]] = mapped_column(Numeric(5, 2))

    # Regulatory Information
    eu_disclosure_threshold: Mapped[Optional[float]] = mapped_column(Numeric(6, 4))
    ifra_restriction_status: Mapped[Optional[str]] = mapped_column(
        String(50)
    )  # 'none', 'restricted', 'banned'
    ifra_restriction_date: Mapped[Optional[datetime]] = mapped_column(Date)

    # External References
    pubchem_cid: Mapped[Optional[int]] = mapped_column(Integer)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    disclosed_allergens = relationship("DisclosedAllergen", back_populates="allergen")
    note_rules = relationship("NoteAllergenRule", back_populates="allergen")
    scent_patterns = relationship("ScentFamilyPattern", back_populates="allergen")
    predictions = relationship("Prediction", back_populates="allergen")

    def __repr__(self) -> str:
        return f"<Allergen(id={self.id}, name='{self.common_name}', cas='{self.cas_number}')>"

    @property
    def is_banned(self) -> bool:
        """Check if this allergen is currently banned."""
        return self.ifra_restriction_status == "banned"

    @property
    def is_restricted(self) -> bool:
        """Check if this allergen has usage restrictions."""
        return self.ifra_restriction_status in ("restricted", "banned")
