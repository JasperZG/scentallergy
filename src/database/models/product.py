"""Product model - Commercial perfume products."""

from datetime import datetime
from typing import Optional, List, Any

from sqlalchemy import String, Text, Integer, Boolean, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.connection import Base
from src.database.types import StringArray, JSONType


class Product(Base):
    """
    Catalog of commercial perfumes with all available metadata.

    Data sourced from Fragrantica, Basenotes, and EU retailer sites.
    """

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Basic Information
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    brand: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    year_released: Mapped[Optional[int]] = mapped_column(Integer, index=True)

    # Classification
    scent_family: Mapped[Optional[str]] = mapped_column(
        String(50), index=True
    )  # floral, oriental, woody, fresh, chypre, fougere
    concentration_type: Mapped[Optional[str]] = mapped_column(
        String(30)
    )  # Parfum, EdP, EdT, EdC
    gender_target: Mapped[Optional[str]] = mapped_column(
        String(20)
    )  # masculine, feminine, unisex
    price_tier: Mapped[Optional[str]] = mapped_column(
        String(20)
    )  # luxury, premium, mass_market

    # Note Pyramid (critical for prediction)
    notes_top: Mapped[Optional[List[str]]] = mapped_column(StringArray())
    notes_heart: Mapped[Optional[List[str]]] = mapped_column(StringArray())
    notes_base: Mapped[Optional[List[str]]] = mapped_column(StringArray())

    # Marketing & Description
    marketing_description: Mapped[Optional[str]] = mapped_column(Text)

    # Regional & Status
    marketed_region: Mapped[Optional[str]] = mapped_column(String(10))  # EU, US, global
    is_in_production: Mapped[bool] = mapped_column(Boolean, default=True)

    # Reformulation Tracking
    reformulation_history: Mapped[Optional[Any]] = mapped_column(
        JSONType()
    )  # [{year: 2010, notes: "..."}]

    # External References
    fragrantica_id: Mapped[Optional[int]] = mapped_column(Integer)
    fragrantica_url: Mapped[Optional[str]] = mapped_column(Text)
    basenotes_id: Mapped[Optional[int]] = mapped_column(Integer)
    source_urls: Mapped[Optional[List[str]]] = mapped_column(StringArray())

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    disclosed_allergens = relationship("DisclosedAllergen", back_populates="product")
    predictions = relationship("Prediction", back_populates="product")
    reaction_logs = relationship("ReactionLog", back_populates="product")
    user_feedback = relationship("UserFeedback", back_populates="product")

    # Unique constraint on name + brand + year
    __table_args__ = (
        Index("idx_products_name_brand", "name", "brand"),
        Index("idx_products_scent_family", "scent_family"),
    )

    def __repr__(self) -> str:
        return f"<Product(id={self.id}, name='{self.name}', brand='{self.brand}', year={self.year_released})>"

    @property
    def all_notes(self) -> List[str]:
        """Get all notes combined from top, heart, and base."""
        notes = []
        if self.notes_top:
            notes.extend(self.notes_top)
        if self.notes_heart:
            notes.extend(self.notes_heart)
        if self.notes_base:
            notes.extend(self.notes_base)
        return notes

    @property
    def note_count(self) -> int:
        """Total number of notes in the pyramid."""
        return len(self.all_notes)

    @property
    def era(self) -> str:
        """Determine the era based on release year."""
        if not self.year_released:
            return "unknown"
        if self.year_released < 2000:
            return "pre_2000"
        elif self.year_released < 2010:
            return "2000_2010"
        else:
            return "post_2010"

    @property
    def concentration_strength(self) -> int:
        """Numeric strength based on concentration type."""
        strength_map = {
            "Parfum": 4,
            "Extrait": 4,
            "Eau de Parfum": 3,
            "EDP": 3,
            "Eau de Toilette": 2,
            "EDT": 2,
            "Eau de Cologne": 1,
            "EDC": 1,
            "Eau Fraiche": 0,
        }
        return strength_map.get(self.concentration_type or "", 2)
