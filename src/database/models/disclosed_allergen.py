"""DisclosedAllergen model - Ground truth from EU product disclosures."""

from datetime import datetime, date
from typing import Optional

from sqlalchemy import String, Text, Numeric, Integer, Date, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.connection import Base


class DisclosedAllergen(Base):
    """
    Verified allergen presence from EU product disclosures.

    This is the ground truth data for supervised learning.
    EU law requires disclosure of the 26 allergens above threshold concentrations.
    """

    __tablename__ = "disclosed_allergens"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign Keys
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id"), nullable=False, index=True
    )
    allergen_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("allergens.id"), nullable=False, index=True
    )

    # Concentration (when disclosed - rare but valuable)
    concentration_percentage: Mapped[Optional[float]] = mapped_column(Numeric(5, 3))

    # Verification Metadata
    disclosure_source: Mapped[Optional[str]] = mapped_column(
        String(100)
    )  # 'official_label', 'brand_website', 'retailer'
    source_url: Mapped[Optional[str]] = mapped_column(Text)
    verification_date: Mapped[Optional[date]] = mapped_column(Date)
    verified_by: Mapped[Optional[str]] = mapped_column(String(100))

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product", back_populates="disclosed_allergens")
    allergen = relationship("Allergen", back_populates="disclosed_allergens")

    # Unique constraint
    __table_args__ = (
        Index("idx_disclosed_product_allergen", "product_id", "allergen_id", unique=True),
    )

    def __repr__(self) -> str:
        return (
            f"<DisclosedAllergen(product_id={self.product_id}, "
            f"allergen_id={self.allergen_id}, source='{self.disclosure_source}')>"
        )

    @property
    def has_concentration(self) -> bool:
        """Check if concentration data is available."""
        return self.concentration_percentage is not None
