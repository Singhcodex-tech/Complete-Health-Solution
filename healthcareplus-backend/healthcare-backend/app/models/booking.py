import enum
import uuid
from datetime import date, datetime, time, timezone

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class BookingStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False
    )
    doctor_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("doctors.id", ondelete="SET NULL"), nullable=True
    )

    service_slug: Mapped[str] = mapped_column(String(80), nullable=False)
    preferred_date: Mapped[date] = mapped_column(Date, nullable=False)
    preferred_time: Mapped[time] = mapped_column(Time, nullable=False)
    is_emergency: Mapped[bool] = mapped_column(Boolean, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus), default=BookingStatus.PENDING, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )

    patient: Mapped["Patient"] = relationship("Patient", back_populates="bookings")
    doctor: Mapped["Doctor"] = relationship("Doctor", back_populates="bookings")
    # Payment for this booking (see app/models/payment.py); joined so every
    # booking response carries its payment status. None for quote-only services.
    payment: Mapped["Payment | None"] = relationship(  # noqa: F821
        "Payment", back_populates="booking", uselist=False, lazy="joined"
    )

    @property
    def patient_name(self) -> str | None:
        user = self.patient.user if self.patient is not None else None
        return user.full_name if user is not None else None

    @property
    def patient_phone(self) -> str | None:
        user = self.patient.user if self.patient is not None else None
        return user.phone if user is not None else None

    @property
    def patient_email(self) -> str | None:
        user = self.patient.user if self.patient is not None else None
        return user.email if user is not None else None

    @property
    def doctor_name(self) -> str | None:
        user = self.doctor.user if self.doctor is not None else None
        return user.full_name if user is not None else None
