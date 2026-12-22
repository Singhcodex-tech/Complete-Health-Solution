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
from app.services.notify import notify_user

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

    # Best-effort: a mail/SMS failure must never break the booking itself.
    service_name = booking.service_slug.replace("-", " ").title()
    notify_user(
        to_email=current_user.email,
        to_phone=current_user.phone,
        subject=f"Booking received: {service_name}",
        message=(
            f"Genki Services: Your booking for {service_name} on {booking.preferred_date} at "
            f"{booking.preferred_time} has been received. Our care team will confirm shortly. "
            f"For emergencies, call 108."
        ),
    )
    # Tell the admins, so a new (or emergency) booking is never missed.
    tag = "EMERGENCY " if booking.is_emergency else ""
    for admin in db.query(User).filter(User.role == UserRole.ADMIN, User.is_active.is_(True)).all():
        notify_user(
            to_email=admin.email,
            to_phone=admin.phone,
            subject=f"{tag}New booking: {service_name}",
            message=(
                f"{tag}New booking from {current_user.full_name} ({current_user.phone}): "
                f"{service_name} on {booking.preferred_date} at {booking.preferred_time}."
            ),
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
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> list[Booking]:
    # Admin only: this exposes every patient's contact details.
    return db.query(Booking).order_by(Booking.created_at.desc()).all()


@router.patch("/{booking_id}/status", response_model=BookingOut)
def update_booking_status(
    booking_id: str,
    payload: BookingStatusUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> Booking:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
    changed = booking.status != payload.status
    booking.status = payload.status
    db.commit()
    db.refresh(booking)
    if changed and booking.patient is not None and booking.patient.user is not None:
        u = booking.patient.user
        service_name = booking.service_slug.replace("-", " ").title()
        label = payload.status.value.replace("_", " ")
        notify_user(
            to_email=u.email,
            to_phone=u.phone,
            subject=f"Your {service_name} booking is {label}",
            message=f"Genki Services: Your booking for {service_name} on {booking.preferred_date} is now {label}.",
        )
    return booking
