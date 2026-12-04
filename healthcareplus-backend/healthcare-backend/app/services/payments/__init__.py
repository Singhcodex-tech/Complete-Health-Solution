from fastapi import HTTPException, status

from app.core.config import settings
from app.services.payments.base import PaymentProvider
from app.services.payments.mock import MockProvider


def get_provider() -> PaymentProvider:
    if settings.PAYMENT_PROVIDER == "mock":
        return MockProvider()
    # Add: if settings.PAYMENT_PROVIDER == "razorpay": return RazorpayProvider()
    raise HTTPException(
        status.HTTP_503_SERVICE_UNAVAILABLE, "Online payments are not available right now."
    )
