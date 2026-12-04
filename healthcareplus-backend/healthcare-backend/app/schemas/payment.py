from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.payment import PaymentMethod, PaymentStatus


class PaymentBrief(BaseModel):
    """Embedded in every order response."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    receipt_no: str
    method: PaymentMethod
    status: PaymentStatus
    amount: float
    amount_paise: int
    paid_at: datetime | None = None


class PaymentOut(PaymentBrief):
    order_id: str | None = None
    booking_id: str | None = None
    currency: str
    provider: str | None = None
    attempts: int = 0
    failure_reason: str | None = None
    created_at: datetime
    refunded_at: datetime | None = None


class PaymentEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event: str
    actor_name: str | None = None
    actor_role: str | None = None
    detail: str | None = None
    created_at: datetime


class PaymentAdminOut(PaymentOut):
    patient_name: str
    patient_phone: str
    patient_email: str
    kind: str  # "order" (lab test pickup) or "booking" (service booking)
    item_label: str  # "3 tests" or the service name
    order_status: str
    order_ref: str
    test_count: int
    lab_names: list[str]
    pickup_date: date | None = None
    provider_order_id: str | None = None
    provider_payment_id: str | None = None
    collected_by_name: str | None = None
    note: str | None = None
    refund_reason: str | None = None


class PaymentAdminDetail(PaymentAdminOut):
    events: list[PaymentEventOut] = []


class PaymentListOut(BaseModel):
    items: list[PaymentAdminOut]
    total: int
    page: int
    page_size: int


class PaymentSummary(BaseModel):
    total_payments: int
    paid_total: float
    paid_online_total: float
    paid_cod_total: float
    cod_to_collect_total: float
    cod_to_collect_count: int
    online_pending_total: float
    online_pending_count: int
    failed_count: int
    refunded_total: float
    refunded_count: int


class StartPaymentOut(BaseModel):
    payment_id: str
    provider: str
    provider_order_id: str
    key_id: str
    amount_paise: int
    currency: str
    receipt_no: str
    prefill_name: str
    prefill_email: str
    prefill_phone: str


class MockPayOut(BaseModel):
    provider_payment_id: str
    provider_signature: str


class VerifyPaymentIn(BaseModel):
    provider_payment_id: str = Field(min_length=3, max_length=64)
    provider_signature: str = Field(min_length=3, max_length=255)


class FailPaymentIn(BaseModel):
    reason: str | None = Field(default=None, max_length=255)


class ChangeMethodIn(BaseModel):
    method: PaymentMethod


class CollectIn(BaseModel):
    note: str | None = Field(default=None, max_length=255)


class AdjustAmountIn(BaseModel):
    amount: float = Field(gt=0, le=1_000_000)
    reason: str = Field(min_length=3, max_length=200)


class RefundIn(BaseModel):
    reason: str = Field(min_length=3, max_length=255)
