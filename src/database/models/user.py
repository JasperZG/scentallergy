"""User-related models - Profiles, reactions, and feedback."""

from datetime import datetime, date
from typing import Optional, List

from sqlalchemy import String, Text, Integer, Date, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.connection import Base
from src.database.types import StringArray, IntegerArray


class UserProfile(Base):
    """
    User allergen profiles for personalized risk scoring.

    Stores known allergies confirmed via patch testing,
    sensitivity levels, and enables personalized product recommendations.
    """

    __tablename__ = "user_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Account Information
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    hashed_password: Mapped[Optional[str]] = mapped_column(String(255))

    # Allergy Profile
    known_allergen_ids: Mapped[Optional[List[int]]] = mapped_column(
        IntegerArray()
    )  # Confirmed allergies
    sensitivity_level: Mapped[Optional[str]] = mapped_column(
        String(20)
    )  # 'mild', 'moderate', 'severe'
    patch_test_date: Mapped[Optional[date]] = mapped_column(Date)

    # API Access
    api_key: Mapped[Optional[str]] = mapped_column(String(64), unique=True)
    tier: Mapped[str] = mapped_column(String(20), default="free")  # 'free', 'premium', 'research'
    rate_limit: Mapped[int] = mapped_column(Integer, default=100)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    reaction_logs = relationship("ReactionLog", back_populates="user")
    feedback = relationship("UserFeedback", back_populates="user")

    def __repr__(self) -> str:
        return f"<UserProfile(id={self.id}, email='{self.email}')>"

    @property
    def has_known_allergies(self) -> bool:
        return bool(self.known_allergen_ids)

    @property
    def allergy_count(self) -> int:
        return len(self.known_allergen_ids) if self.known_allergen_ids else 0


class ReactionLog(Base):
    """
    Reaction logs for tracking allergic reactions and improving ML models.

    Users can report when they have allergic reactions to products,
    which helps validate predictions and improve accuracy over time.
    """

    __tablename__ = "reaction_logs"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign Keys
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("user_profiles.id"), nullable=False
    )
    product_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("products.id")
    )

    # Reaction Details
    reaction_date: Mapped[Optional[date]] = mapped_column(Date)
    symptoms: Mapped[Optional[List[str]]] = mapped_column(StringArray())
    severity: Mapped[Optional[str]] = mapped_column(
        String(20)
    )  # 'mild', 'moderate', 'severe'
    suspected_allergen_ids: Mapped[Optional[List[int]]] = mapped_column(IntegerArray())

    # Documentation
    notes: Mapped[Optional[str]] = mapped_column(Text)
    photo_urls: Mapped[Optional[List[str]]] = mapped_column(StringArray())

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("UserProfile", back_populates="reaction_logs")
    product = relationship("Product", back_populates="reaction_logs")

    def __repr__(self) -> str:
        return (
            f"<ReactionLog(id={self.id}, user_id={self.user_id}, "
            f"product_id={self.product_id}, severity='{self.severity}')>"
        )


class UserFeedback(Base):
    """
    User feedback and crowdsourced corrections.

    Enables users to confirm or dispute predictions,
    report reactions, and improve data quality.
    """

    __tablename__ = "user_feedback"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign Keys
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id"), nullable=False
    )
    allergen_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("allergens.id")
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("user_profiles.id")
    )

    # Feedback Details
    feedback_type: Mapped[Optional[str]] = mapped_column(
        String(30)
    )  # 'confirmed', 'disputed', 'reaction_reported'
    confidence: Mapped[Optional[int]] = mapped_column(Integer)  # 1-5 scale

    # Documentation
    notes: Mapped[Optional[str]] = mapped_column(Text)
    photo_url: Mapped[Optional[str]] = mapped_column(Text)

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    product = relationship("Product", back_populates="user_feedback")
    user = relationship("UserProfile", back_populates="feedback")

    def __repr__(self) -> str:
        return (
            f"<UserFeedback(id={self.id}, product_id={self.product_id}, "
            f"type='{self.feedback_type}')>"
        )
