import csv
import io
from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, contains_eager, joinedload, selectinload

from app.auth.dependencies import require_roles
from app.core.ratelimit import rate_limit
from app.database import get_db
from app.models.order import Order
from app.models.payment import Payment, PaymentMethod, PaymentStatus
from app.models.user import User, UserRole
from app.schemas.payment import (
    AdjustAmountIn,
    ChangeMethodIn,
    CollectIn,
    FailPaymentIn,
    MockPayOut,
    PaymentAdminDetail,
    PaymentAdminOut,
    PaymentEventOut,
    PaymentListOut,
    PaymentOut,
    PaymentSummary,
    RefundIn,
    StartPaymentOut,
    VerifyPaymentIn,
)
from app.services.payments import get_provider, service
from app.services.payments.mock import MockProvider
from app.services.notify import notify_user

router = APIRouter(prefix="/payments", tags=["Payments"])
_limit = Depends(rate_limit("payments", 30, 60))


# ── helpers ──────────────────────────────────────────────────────────────
def _get(db: Session, payment_id: str) -> Payment:
    payment = (
        db.query(Payment)
        .options(joinedload(Payment.user), joinedload(Payment.collected_by))
        .filter(Payment.id == payment_id)
        .first()
    )
    if payment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment not found")
    return payment


def _get_own(db: Session, payment_id: str, user: User) -> Payment:
    payment = _get(db, payment_id)
    if payment.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment not found")  # don't reveal it exists
    return payment


def _admin_out(p: Payment) -> PaymentAdminOut:
    order, booking = p.order, p.booking
    data = PaymentOut.model_validate(p).model_dump()
    if order is not None:
        target = dict(
            kind="order",
            item_label=f"{len(order.items)} test{'' if len(order.items) == 1 else 's'}",
            order_status=order.status.value,
            order_ref=order.id[:8],
            test_count=len(order.items),
            lab_names=sorted({i.lab_company_name for i in order.items}),
            pickup_date=order.pickup_date,
        )
    else:
        target = dict(
            kind="booking",
            item_label=booking.service_slug.replace("-", " ").title(),
            order_status=booking.status.value,
            order_ref=booking.id[:8],
            test_count=0,
            lab_names=[],
            pickup_date=booking.preferred_date,
        )
    data.update(
        target,
        patient_name=p.user.full_name,
        patient_phone=p.user.phone,
        patient_email=p.user.email,
        provider_order_id=p.provider_order_id,
        provider_payment_id=p.provider_payment_id,
        collected_by_name=p.collected_by.full_name if p.collected_by else None,
        note=p.note,
        refund_reason=p.refund_reason,
    )
    return PaymentAdminOut(**data)


def _filtered_query(
    db: Session,
    status_: PaymentStatus | None,
    method: PaymentMethod | None,
    q: str | None,
    date_from: date | None,
    date_to: date | None,
):
    query = (
        db.query(Payment)
        .join(Payment.user)
        .outerjoin(Payment.order)
        .outerjoin(Payment.booking)
        .options(
            contains_eager(Payment.user),
            contains_eager(Payment.order).selectinload(Order.items),
            contains_eager(Payment.booking),
            selectinload(Payment.collected_by),
        )
    )
    if status_:
        query = query.filter(Payment.status == status_.value)
    if method:
        query = query.filter(Payment.method == method.value)
    if date_from:
        query = query.filter(Payment.created_at >= datetime.combine(date_from, time.min))
    if date_to:
        query = query.filter(Payment.created_at < datetime.combine(date_to + timedelta(days=1), time.min))
    if q and q.strip():
        like = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Payment.receipt_no.ilike(like),
                Payment.provider_payment_id.ilike(like),
                Payment.provider_order_id.ilike(like),
                Payment.order_id.ilike(f"{q.strip()}%"),
                Payment.booking_id.ilike(f"{q.strip()}%"),
                User.full_name.ilike(like),
                User.phone.ilike(like),
                User.email.ilike(like),
            )
        )
    return query


# ── patient ──────────────────────────────────────────────────────────────
@router.get("/me", response_model=list[PaymentOut])
def my_payments(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PATIENT)),
) -> list[Payment]:
    return (
        db.query(Payment)
        .filter(Payment.user_id == current_user.id)
        .order_by(Payment.created_at.desc())
        .all()
    )


@router.post("/{payment_id}/start", response_model=StartPaymentOut, dependencies=[_limit])
def start_payment(
    payment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PATIENT)),
) -> StartPaymentOut:
    """Open (or re-open) the online checkout for this payment."""
    payment = service.start_online(db, _get_own(db, payment_id, current_user), current_user)
    return StartPaymentOut(
        payment_id=payment.id,
        provider=payment.provider or get_provider().name,
        provider_order_id=payment.provider_order_id,
        key_id=get_provider().public_config()["key_id"],
        amount_paise=payment.amount_paise,
        currency=payment.currency,
        receipt_no=payment.receipt_no,
        prefill_name=current_user.full_name,
        prefill_email=current_user.email,
        prefill_phone=current_user.phone,
    )


@router.post("/{payment_id}/mock-pay", response_model=MockPayOut, dependencies=[_limit])
def mock_pay(
    payment_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PATIENT)),
) -> MockPayOut:
    """TEST GATEWAY ONLY: simulates the customer paying on the gateway page and
    returns what the gateway would hand back. The real flow (/verify) stays identical."""
    provider = get_provider()
    if not isinstance(provider, MockProvider):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    payment = _get_own(db, payment_id, current_user)
    if payment.method != PaymentMethod.ONLINE.value or not payment.provider_order_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Start the online payment first.")
    if payment.status not in service.OPEN_STATES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"This payment is already {payment.status}.")
    pid, sig = provider.simulate_payment(payment.provider_order_id)
    return MockPayOut(provider_payment_id=pid, provider_signature=sig)


@router.post("/{payment_id}/verify", response_model=PaymentOut, dependencies=[_limit])
def verify_payment(
    payment_id: str,
    payload: VerifyPaymentIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PATIENT)),
) -> Payment:
    payment = _get_own(db, payment_id, current_user)
    was_paid = payment.status == PaymentStatus.PAID.value
    payment = service.verify_online(
        db, payment, current_user, payload.provider_payment_id, payload.provider_signature
    )
    if not was_paid:
        notify_user(
            to_email=current_user.email,
            to_phone=current_user.phone,
            subject="Payment received",
            message=f"Genki Services: Payment of Rs.{payment.amount:.0f} received. Receipt {payment.receipt_no}. Thank you!",
        )
    return payment


@router.post("/{payment_id}/fail", response_model=PaymentOut, dependencies=[_limit])
def fail_payment(
    payment_id: str,
    payload: FailPaymentIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PATIENT)),
) -> Payment:
    """The checkout was closed or declined. Keeps the order; the patient can retry or pay cash."""
    return service.mark_failed(db, _get_own(db, payment_id, current_user), current_user, payload.reason)


@router.post("/{payment_id}/change-method", response_model=PaymentOut, dependencies=[_limit])
def change_method(
    payment_id: str,
    payload: ChangeMethodIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.PATIENT)),
) -> Payment:
    return service.change_method(db, _get_own(db, payment_id, current_user), current_user, payload.method)


# ── rider / admin ────────────────────────────────────────────────────────
@router.post("/{payment_id}/collect", response_model=PaymentOut)
def collect_cod(
    payment_id: str,
    payload: CollectIn,
    db: Session = Depends(get_db),
    actor: User = Depends(require_roles(UserRole.ADMIN, UserRole.RIDER)),
) -> Payment:
    """Cash received. The assigned rider (at pickup) or an admin marks a COD payment as collected."""
    payment = service.mark_collected(db, _get(db, payment_id), actor, payload.note)
    return payment


# ── admin ────────────────────────────────────────────────────────────────
@router.get("/admin/list", response_model=PaymentListOut)
def admin_list(
    status_: PaymentStatus | None = Query(None, alias="status"),
    method: PaymentMethod | None = None,
    q: str | None = Query(None, max_length=100),
    date_from: date | None = None,
    date_to: date | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> PaymentListOut:
    query = _filtered_query(db, status_, method, q, date_from, date_to)
    total = query.count()
    rows = (
        query.order_by(Payment.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaymentListOut(items=[_admin_out(p) for p in rows], total=total, page=page, page_size=page_size)


@router.get("/admin/summary", response_model=PaymentSummary)
def admin_summary(
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> PaymentSummary:
    query = db.query(
        Payment.method, Payment.status, func.count(Payment.id), func.coalesce(func.sum(Payment.amount_paise), 0)
    )
    if date_from:
        query = query.filter(Payment.created_at >= datetime.combine(date_from, time.min))
    if date_to:
        query = query.filter(Payment.created_at < datetime.combine(date_to + timedelta(days=1), time.min))
    rows = query.group_by(Payment.method, Payment.status).all()

    count = {(m, s): c for m, s, c, _ in rows}
    paise = {(m, s): int(a) for m, s, _, a in rows}
    by_status = lambda s: sum(a for (m, st), a in paise.items() if st == s)  # noqa: E731
    count_status = lambda s: sum(c for (m, st), c in count.items() if st == s)  # noqa: E731
    PAID, PEND = PaymentStatus.PAID.value, PaymentStatus.PENDING.value
    ONLINE, COD = PaymentMethod.ONLINE.value, PaymentMethod.COD.value
    return PaymentSummary(
        total_payments=sum(count.values()),
        paid_total=by_status(PAID) / 100,
        paid_online_total=paise.get((ONLINE, PAID), 0) / 100,
        paid_cod_total=paise.get((COD, PAID), 0) / 100,
        cod_to_collect_total=paise.get((COD, PEND), 0) / 100,
        cod_to_collect_count=count.get((COD, PEND), 0),
        online_pending_total=(paise.get((ONLINE, PEND), 0) + paise.get((ONLINE, PaymentStatus.FAILED.value), 0)) / 100,
        online_pending_count=count.get((ONLINE, PEND), 0) + count.get((ONLINE, PaymentStatus.FAILED.value), 0),
        failed_count=count_status(PaymentStatus.FAILED.value),
        refunded_total=by_status(PaymentStatus.REFUNDED.value) / 100,
        refunded_count=count_status(PaymentStatus.REFUNDED.value),
    )


def _csv_cell(value) -> str:
    """Neutralise spreadsheet formulas (=, +, -, @) so exported text can't run in Excel."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


@router.get("/admin/export.csv")
def admin_export(
    status_: PaymentStatus | None = Query(None, alias="status"),
    method: PaymentMethod | None = None,
    q: str | None = Query(None, max_length=100),
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> Response:
    rows = (
        _filtered_query(db, status_, method, q, date_from, date_to)
        .order_by(Payment.created_at.desc())
        .limit(10000)
        .all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Receipt", "Created (UTC)", "Paid (UTC)", "Type", "Ref", "Patient", "Phone", "Email", "Labs", "Item",
        "Method", "Status", "Amount (INR)", "Gateway", "Gateway order id", "Gateway payment id",
        "Collected by", "Refund reason", "Failure reason",
    ])
    for p in rows:
        a = _admin_out(p)
        writer.writerow([_csv_cell(v) for v in [
            a.receipt_no, a.created_at.isoformat(timespec="seconds"),
            a.paid_at.isoformat(timespec="seconds") if a.paid_at else "", a.kind, a.order_ref, a.patient_name,
            a.patient_phone, a.patient_email, "; ".join(a.lab_names), a.item_label, a.method.value,
            a.status.value, f"{a.amount:.2f}", a.provider or "", a.provider_order_id or "",
            a.provider_payment_id or "", a.collected_by_name or "", a.refund_reason or "", a.failure_reason or "",
        ]])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="genki-payments.csv"'},
    )


@router.get("/admin/{payment_id}", response_model=PaymentAdminDetail)
def admin_detail(
    payment_id: str,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> PaymentAdminDetail:
    payment = _get(db, payment_id)
    base = _admin_out(payment).model_dump()
    return PaymentAdminDetail(
        **base, events=[PaymentEventOut.model_validate(e) for e in payment.events]
    )


@router.post("/{payment_id}/adjust-amount", response_model=PaymentOut)
def adjust_payment_amount(
    payment_id: str,
    payload: AdjustAmountIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> Payment:
    """Set the final amount on an unpaid payment (the booking price is only a starting price)."""
    return service.adjust_amount(db, _get(db, payment_id), admin, payload.amount, payload.reason)


@router.post("/{payment_id}/refund", response_model=PaymentOut)
def refund_payment(
    payment_id: str,
    payload: RefundIn,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> Payment:
    return service.refund(db, _get(db, payment_id), admin, payload.reason)
