from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth.dependencies import require_roles, require_verified_patient
from app.database import get_db
from app.models.booking import Booking
from app.models.patient import Patient
from app.services.payments import service as payment_service
from app.services.service_pricing import SERVICE_PRICES_RUPEES, price_rupees_for
from app.models.user import User, UserRole
from app.schemas.booking import BookingCreate, BookingOut, BookingStatusUpdate
from app.services.sms import send_booking_confirmation_sms

router = APIRouter(prefix="/bookings", tags=["Bookings"])


@router.post("/", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
    payload: BookingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_patient),
) -> Booking:
    patient = db.query(Patient).filter(Patient.user_id == current_user.id).first()
    if patient is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Patient profile not found")

    booking = Booking(patient_id=patient.id, **payload.model_dump(exclude={"payment_method"}))

    # Services with a fixed starting price get a payment record in the same
    # transaction. The server picks the amount, never the browser.
    price = price_rupees_for(payload.service_slug)
    if price is not None:
        booking.payment = payment_service.build_payment(price, current_user, payload.payment_method)
    db.add(booking)
    db.flush()
    if booking.payment is not None:
        payment_service.record_created(db, booking.payment, current_user)
    db.commit()
    db.refresh(booking)

    # Fire-and-forget: never let an SMS failure break the booking itself.
    send_booking_confirmation_sms(
        to_phone=current_user.phone,
        service_name=booking.service_slug.replace("-", " ").title(),
        date=str(booking.preferred_date),
        time=str(booking.preferred_time),
    )

    return booking


@router.get("/pricing", response_model=dict[str, int])
def booking_pricing() -> dict[str, int]:
    """Starting price (rupees) for every service that takes payment at booking.
    Services missing from this list are quote-only or free."""
    return SERVICE_PRICES_RUPEES


@router.get("/me", response_model=list[BookingOut])
def list_my_bookings(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PATIENT)),
) -> list[Booking]:
    patient = db.query(Patient).filter(Patient.user_id == current_user.id).first()
    if patient is None:
        return []
    return (
        db.query(Booking)
        .filter(Booking.patient_id == patient.id)
        .order_by(Booking.created_at.desc())
        .all()
    )


@router.get("/", response_model=list[BookingOut])
def list_all_bookings(
    db: Session = Depends(get_db),
    _staff: User = Depends(require_roles(UserRole.ADMIN, UserRole.DOCTOR, UserRole.NURSE)),
) -> list[Booking]:
    return db.query(Booking).order_by(Booking.created_at.desc()).all()


@router.patch("/{booking_id}/status", response_model=BookingOut)
def update_booking_status(
    booking_id: str,
    payload: BookingStatusUpdate,
    db: Session = Depends(get_db),
    _staff: User = Depends(require_roles(UserRole.ADMIN, UserRole.DOCTOR, UserRole.NURSE)),
) -> Booking:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
    booking.status = payload.status
    db.commit()
    db.refresh(booking)
    return booking
