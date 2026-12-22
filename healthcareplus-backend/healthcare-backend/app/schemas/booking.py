from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict

from app.models.booking import BookingStatus
from app.models.payment import PaymentMethod
from app.schemas.payment import PaymentBrief


class BookingCreate(BaseModel):
    service_slug: str
    preferred_date: date
    preferred_time: time
    is_emergency: bool = False
    notes: str | None = None
    doctor_id: str | None = None
    # How the patient will pay. Ignored for services with no fixed price (custom quote, free).
    payment_method: PaymentMethod = PaymentMethod.COD


class BookingStatusUpdate(BaseModel):
    status: BookingStatus


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    doctor_id: str | None
    service_slug: str
    preferred_date: date
    preferred_time: time
    is_emergency: bool
    notes: str | None
    status: BookingStatus
    created_at: datetime
    # Contact details for the admin panel (a patient sees only their own).
    patient_name: str | None = None
    patient_phone: str | None = None
    patient_email: str | None = None
    doctor_name: str | None = None
    payment: PaymentBrief | None = None
