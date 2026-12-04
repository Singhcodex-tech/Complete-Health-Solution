"""All payment state changes live here, so every rule (and every audit-log
entry) is enforced in one place no matter which endpoint triggers it."""
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.order import Order
from app.models.payment import Payment, PaymentEvent, PaymentMethod, PaymentStatus
from app.models.user import User, UserRole
from app.services.payments import get_provider

OPEN_STATES = (PaymentStatus.PENDING.value, PaymentStatus.FAILED.value)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _bad(detail: str, code: int = status.HTTP_400_BAD_REQUEST) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def log_event(db: Session, payment: Payment, event: str, actor: User | None = None, detail: str | None = None) -> None:
    db.add(
        PaymentEvent(
            payment_id=payment.id,
            event=event,
            actor_user_id=actor.id if actor else None,
            actor_name=actor.full_name if actor else None,
            actor_role=actor.role.value if actor else None,
            detail=(detail or None) and detail[:500],
        )
    )


def to_paise(rupees: float) -> int:
    return int(round(rupees * 100))


def new_receipt_no(payment_id: str) -> str:
    return f"JVN-{_now():%Y%m%d}-{payment_id.replace('-', '')[:6].upper()}"


def build_payment(order_total: float, user: User, method: PaymentMethod) -> Payment:
    """Create (not yet saved) the payment for a new order. Called inside the
    order-creation transaction, so an order never exists without its payment."""
    amount = to_paise(order_total)
    if method == PaymentMethod.ONLINE and amount <= 0:
        raise _bad("This order has no payable amount, so it can't be paid online.")
    payment_id = str(uuid.uuid4())
    return Payment(
        id=payment_id,
        receipt_no=new_receipt_no(payment_id),
        user_id=user.id,
        amount_paise=amount,
        currency=settings.PAYMENT_CURRENCY,
        method=method.value,
        status=PaymentStatus.PENDING.value,
        provider=settings.PAYMENT_PROVIDER if method == PaymentMethod.ONLINE else None,
    )


def record_created(db: Session, payment: Payment, actor: User) -> None:
    log_event(
        db, payment, "created", actor,
        f"{payment.method} payment of {payment.amount:.2f} {payment.currency}",
    )


# ── online ───────────────────────────────────────────────────────────────
def start_online(db: Session, payment: Payment, actor: User) -> Payment:
    if payment.method != PaymentMethod.ONLINE.value:
        raise _bad("This payment is set to cash on delivery. Switch to online payment first.")
    if payment.status not in OPEN_STATES:
        raise _bad(f"This payment is already {payment.status}.")
    if payment.amount_paise <= 0:
        raise _bad("Nothing to pay for this order.")

    provider = get_provider()
    if not payment.provider_order_id:  # reuse the gateway order on retries, like Razorpay allows
        payment.provider = provider.name
        payment.provider_order_id = provider.create_order(
            payment.amount_paise, payment.currency, payment.receipt_no
        )
    payment.status = PaymentStatus.PENDING.value
    payment.failure_reason = None
    payment.attempts += 1
    log_event(db, payment, "online_started", actor, f"attempt {payment.attempts}, gateway order {payment.provider_order_id}")
    db.commit()
    db.refresh(payment)
    return payment


def verify_online(db: Session, payment: Payment, actor: User, provider_payment_id: str, signature: str) -> Payment:
    if payment.status == PaymentStatus.PAID.value:
        if payment.provider_payment_id == provider_payment_id:
            return payment  # same confirmation twice (double click, retry): already done
        raise _bad("This payment is already paid.")
    if payment.method != PaymentMethod.ONLINE.value or not payment.provider_order_id:
        raise _bad("No online payment is in progress for this order.")
    if payment.status not in OPEN_STATES:
        raise _bad(f"This payment is {payment.status} and can't be confirmed.")

    if not get_provider().verify_signature(payment.provider_order_id, provider_payment_id, signature):
        log_event(db, payment, "signature_mismatch", actor, f"payment id {provider_payment_id}")
        db.commit()
        raise _bad("Payment could not be verified. If money was deducted it will be reviewed by our team.")

    payment.status = PaymentStatus.PAID.value
    payment.provider_payment_id = provider_payment_id
    payment.provider_signature = signature
    payment.failure_reason = None
    payment.paid_at = _now()
    log_event(db, payment, "paid_online", actor, f"gateway payment {provider_payment_id}")
    db.commit()
    db.refresh(payment)
    return payment


def mark_failed(db: Session, payment: Payment, actor: User, reason: str | None) -> Payment:
    if payment.method != PaymentMethod.ONLINE.value or payment.status != PaymentStatus.PENDING.value:
        raise _bad("Only an online payment in progress can be marked as failed.")
    payment.status = PaymentStatus.FAILED.value
    payment.failure_reason = (reason or "Payment was not completed")[:255]
    log_event(db, payment, "online_failed", actor, payment.failure_reason)
    db.commit()
    db.refresh(payment)
    return payment


def change_method(db: Session, payment: Payment, actor: User, method: PaymentMethod) -> Payment:
    if payment.status not in OPEN_STATES:
        raise _bad(f"This payment is already {payment.status}, so the method can't be changed.")
    if payment.method == method.value:
        return payment
    if method == PaymentMethod.ONLINE and payment.amount_paise <= 0:
        raise _bad("Nothing to pay for this order.")
    old = payment.method
    payment.method = method.value
    payment.status = PaymentStatus.PENDING.value
    payment.failure_reason = None
    payment.provider = settings.PAYMENT_PROVIDER if method == PaymentMethod.ONLINE else payment.provider
    log_event(db, payment, "method_changed", actor, f"{old} -> {method.value}")
    db.commit()
    db.refresh(payment)
    return payment


# ── cash on delivery ─────────────────────────────────────────────────────
def mark_collected(db: Session, payment: Payment, actor: User, note: str | None) -> Payment:
    if payment.method != PaymentMethod.COD.value:
        raise _bad("Only cash on delivery payments are collected in cash.")
    if payment.status == PaymentStatus.PAID.value:
        raise _bad("This payment is already marked as collected.")
    if payment.status != PaymentStatus.PENDING.value:
        raise _bad(f"This payment is {payment.status} and can't be collected.")
    order: Order | None = payment.order
    # Riders only handle cash for the lab orders assigned to them; booking cash is an admin job.
    if actor.role == UserRole.RIDER and (order is None or order.rider_id != actor.id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "This order isn't assigned to you.")

    payment.status = PaymentStatus.PAID.value
    payment.paid_at = _now()
    payment.collected_by_id = actor.id
    payment.note = (note or "")[:255] or None
    log_event(db, payment, "cod_collected", actor, payment.note)
    db.commit()
    db.refresh(payment)
    return payment


# ── amount change (admin) ────────────────────────────────────────────────
def adjust_amount(db: Session, payment: Payment, actor: User, amount_rupees: float, reason: str) -> Payment:
    """Final bill differs from the starting price (e.g. 3 days of nursing). Only
    while unpaid; a paid amount can only be refunded, never edited."""
    if payment.status not in OPEN_STATES:
        raise _bad(f"This payment is already {payment.status}, so its amount can't be changed.")
    new_paise = to_paise(amount_rupees)
    if new_paise <= 0:
        raise _bad("Amount must be greater than zero.")
    if new_paise == payment.amount_paise:
        return payment
    old = payment.amount_paise
    payment.amount_paise = new_paise
    if payment.provider_order_id:
        # The gateway order was created for the old amount; a fresh one is made on the next attempt.
        payment.provider_order_id = None
        payment.status = PaymentStatus.PENDING.value
    log_event(db, payment, "amount_changed", actor, f"{old / 100:.2f} -> {new_paise / 100:.2f}: {reason}")
    db.commit()
    db.refresh(payment)
    return payment


# ── refunds (admin) ──────────────────────────────────────────────────────
def refund(db: Session, payment: Payment, actor: User, reason: str) -> Payment:
    if payment.status != PaymentStatus.PAID.value:
        raise _bad("Only a paid payment can be refunded.")
    # Real gateway: call provider.refund(...) here before changing the record.
    payment.status = PaymentStatus.REFUNDED.value
    payment.refunded_at = _now()
    payment.refund_reason = reason[:255]
    log_event(db, payment, "refunded", actor, reason)
    db.commit()
    db.refresh(payment)
    return payment
