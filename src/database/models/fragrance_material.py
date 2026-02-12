"""FragranceMaterial model - Extended chemical database beyond 26 allergens."""

from datetime import datetime
from typing import Optional, List

from sqlalchemy import String, Text, Numeric, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from src.database.connection import Base
from src.database.types import StringArray, IntegerArray


class FragranceMaterial(Base):
    """
    Extended chemical database of 500+ common fragrance materials.

    Goes beyond the 26 allergens to include synthetic and natural materials
    commonly used in perfumery. Links materials to which allergens they contain.
    """

    __tablename__ = "fragrance_materials"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Identification
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    alternative_names: Mapped[Optional[List[str]]] = mapped_column(StringArray())
    cas_number: Mapped[Optional[str]] = mapped_column(String(20))

    # Chemical Properties
    smiles: Mapped[Optional[str]] = mapped_column(Text)
    molecular_weight: Mapped[Optional[float]] = mapped_column(Numeric(10, 4))

    # Scent Profile
    scent_profile: Mapped[Optional[List[str]]] = mapped_column(StringArray())

    # Classification
    material_type: Mapped[Optional[str]] = mapped_column(
        String(30)
    )  # 'natural', 'synthetic', 'semi-synthetic'
    chemical_class: Mapped[Optional[str]] = mapped_column(
        String(50)
    )  # 'terpene', 'musk', 'aldehyde', 'ester', etc.

    # Usage Information
    typical_usage_percent_min: Mapped[Optional[float]] = mapped_column(Numeric(5, 3))
    typical_usage_percent_max: Mapped[Optional[float]] = mapped_column(Numeric(5, 3))

    # Allergen Content (links to which of 26 allergens this material contains)
    contains_allergen_ids: Mapped[Optional[List[int]]] = mapped_column(IntegerArray())

    # External References
    pubchem_cid: Mapped[Optional[int]] = mapped_column(Integer)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<FragranceMaterial(id={self.id}, name='{self.name}', type='{self.material_type}')>"

    @property
    def is_synthetic(self) -> bool:
        return self.material_type == "synthetic"

    @property
    def is_natural(self) -> bool:
        return self.material_type == "natural"

    @property
    def contains_allergens(self) -> bool:
        """Check if this material contains any of the 26 regulated allergens."""
        return bool(self.contains_allergen_ids)
