import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class PaymentMethod(str, enum.Enum):
    COD = "cod"  # cash handed to the rider at sample pickup
    ONLINE = "online"  # UPI / card / netbanking through the payment gateway


class PaymentStatus(str, enum.Enum):
    PENDING = "pending"  # waiting: for online = not paid yet, for COD = cash not collected yet
    PAID = "paid"
    FAILED = "failed"  # online attempt failed or was abandoned; can be retried
    REFUNDED = "refunded"
    CANCELLED = "cancelled"


class Payment(Base):
    """One payment record per order. Money is stored in paise (integer) like
    Razorpay does, so there is never float rounding in the books.

    method/status are plain strings validated by the enums above, so adding a
    status later never needs a database enum migration."""

    __tablename__ = "payments"
    __table_args__ = (
        Index("ix_payments_status_created", "status", "created_at"),
        # A payment belongs to exactly one thing: a lab order OR a service booking.
        CheckConstraint("(order_id IS NULL) <> (booking_id IS NULL)", name="ck_payments_one_target"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    receipt_no: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)

    # RESTRICT: a payment record is financial history, it must not vanish with an order or user.
    order_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("orders.id", ondelete="RESTRICT"), unique=True, nullable=True
    )
    booking_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("bookings.id", ondelete="RESTRICT"), unique=True, nullable=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )

    amount_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="INR", nullable=False)
    method: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[str] = mapped_column(String(12), default=PaymentStatus.PENDING.value, index=True, nullable=False)

    # Gateway details (online only). provider = "mock" now, "razorpay" later.
    provider: Mapped[str | None] = mapped_column(String(20), nullable=True)
    provider_order_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    provider_payment_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    provider_signature: Mapped[str | None] = mapped_column(String(255), nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failure_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # COD collection
    collected_by_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)

    refunded_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    refund_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now, index=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=_now, onupdate=_now, nullable=False)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    order: Mapped["Order | None"] = relationship("Order", back_populates="payment")  # noqa: F821
    booking: Mapped["Booking | None"] = relationship("Booking", back_populates="payment")  # noqa: F821
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])  # noqa: F821
    collected_by: Mapped["User | None"] = relationship("User", foreign_keys=[collected_by_id])  # noqa: F821
    events: Mapped[list["PaymentEvent"]] = relationship(
        "PaymentEvent",
        back_populates="payment",
        cascade="all, delete-orphan",
        order_by="PaymentEvent.created_at",
    )

    @property
    def amount(self) -> float:
        return self.amount_paise / 100


class PaymentEvent(Base):
    """Append-only audit trail: every state change, who did it, and when."""

    __tablename__ = "payment_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    payment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("payments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    event: Mapped[str] = mapped_column(String(40), nullable=False)
    actor_user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    actor_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    actor_role: Mapped[str | None] = mapped_column(String(12), nullable=True)
    detail: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now, nullable=False)

    payment: Mapped["Payment"] = relationship("Payment", back_populates="events")
