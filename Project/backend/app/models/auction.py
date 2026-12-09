import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.user import User


class Auction(Base):
    __tablename__ = "auctions"
    __table_args__ = (
        CheckConstraint("start_price > 0", name="ck_auctions_start_price_positive"),
        CheckConstraint("min_increment > 0", name="ck_auctions_min_increment_positive"),
        CheckConstraint("current_price >= start_price", name="ck_auctions_current_price_ge_start"),
        CheckConstraint("bid_count >= 0", name="ck_auctions_bid_count_non_negative"),
        CheckConstraint("extended_count >= 0", name="ck_auctions_extended_count_non_negative"),
        CheckConstraint("end_time > starts_at", name="ck_auctions_end_after_start"),
        CheckConstraint("status IN ('live', 'ended')", name="ck_auctions_status_valid"),
        CheckConstraint(
            "winning_amount IS NULL OR winning_amount >= start_price",
            name="ck_auctions_winning_amount_valid",
        ),
        Index("ix_auctions_status_end_time", "status", "end_time"),
        Index("ix_auctions_status_created_at", "status", "created_at"),
        Index("ix_auctions_status_current_price", "status", "current_price"),
        Index("ix_auctions_category_status", "category", "status"),
        Index("ix_auctions_seller_id", "seller_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    seller_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    image_key: Mapped[str | None] = mapped_column(String(255), nullable=True)

    start_price: Mapped[int] = mapped_column(BigInteger, nullable=False)
    min_increment: Mapped[int] = mapped_column(BigInteger, nullable=False)
    current_price: Mapped[int] = mapped_column(BigInteger, nullable=False)
    bid_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    starts_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="live")

    winner_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    winning_amount: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    extended_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    seller: Mapped[User] = relationship(foreign_keys=[seller_id])
    winner: Mapped[User | None] = relationship(foreign_keys=[winner_id])
