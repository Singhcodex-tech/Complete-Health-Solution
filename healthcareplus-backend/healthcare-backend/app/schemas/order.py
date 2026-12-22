from typing import Literal
from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.order import OrderStatus, OTPPurpose
from app.models.payment import PaymentMethod
from app.schemas.payment import PaymentBrief


class BranchItem(BaseModel):
    lab_id: str
    test_id: str


class OrderCreate(BaseModel):
    lab_test_ids: list[str] = []  # legacy company-level tests
    branch_items: list[BranchItem] = []  # pin-code branch prices
    pickup_address: str = Field(min_length=5, max_length=500)
    pickup_date: date
    pickup_time: time
    notes: str | None = None
    # How the patient will pay. Defaults to cash on delivery for older clients.
    payment_method: PaymentMethod = PaymentMethod.COD

    @model_validator(mode="after")
    def _need_items(self):
        if not self.lab_test_ids and not self.branch_items:
            raise ValueError("Select at least one test.")
        return self


class OrderAssignRider(BaseModel):
    rider_id: str


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    lab_test_id: str
    lab_company_id: str
    lab_company_name: str
    test_name: str
    price: float


class OrderLabDropoffOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    lab_company_id: str
    lab_company_name: str
    verified_at: datetime | None
    lab_address: str = ""
    lab_contact_phone: str = ""


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    rider_id: str | None
    pickup_address: str
    pickup_date: date
    pickup_time: time
    notes: str | None
    total_amount: float
    status: OrderStatus
    created_at: datetime
    picked_up_at: datetime | None
    at_lab_at: datetime | None
    completed_at: datetime | None
    patient_name: str | None = None
    patient_phone: str | None = None
    rider_issue: str | None = None
    rider_issue_at: datetime | None = None
    items: list[OrderItemOut] = []
    lab_dropoffs: list[OrderLabDropoffOut] = []
    payment: PaymentBrief | None = None


class RiderIssuePayload(BaseModel):
    reason: Literal[
        "patient_unavailable", "wrong_address", "patient_cancelled", "lab_closed", "other"
    ]
    note: str | None = Field(default=None, max_length=300)


class OTPRequestPayload(BaseModel):
    purpose: OTPPurpose
    lab_company_id: str | None = None


class OTPVerifyPayload(BaseModel):
    purpose: OTPPurpose
    code: str = Field(min_length=4, max_length=8)
    lab_company_id: str | None = None


class OTPActionResponse(BaseModel):
    message: str
    order_status: OrderStatus | None = None


class RiderCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str
    phone: str = Field(min_length=7, max_length=20)
    password: str = Field(min_length=6, max_length=128)


class RiderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    email: str
    phone: str
    is_active: bool


class AnalyticsSummary(BaseModel):
    total_orders: int
    total_revenue: float
    orders_by_status: dict[str, int]
    revenue_by_lab: dict[str, float]
    rider_performance: list[dict]
