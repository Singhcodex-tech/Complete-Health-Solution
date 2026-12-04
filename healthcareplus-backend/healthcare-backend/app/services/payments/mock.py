import hashlib
import hmac
import uuid

from app.core.config import settings
from app.services.payments.base import PaymentProvider


class MockProvider(PaymentProvider):
    """Test gateway. Behaves like Razorpay on the wire: an order id up front, then a
    payment id + HMAC signature that the backend verifies. Only difference: the
    signature is produced by simulate_payment() instead of by Razorpay's servers."""

    name = "mock"

    def _sign(self, provider_order_id: str, provider_payment_id: str) -> str:
        message = f"{provider_order_id}|{provider_payment_id}".encode()
        return hmac.new(settings.PAYMENT_MOCK_SECRET.encode(), message, hashlib.sha256).hexdigest()

    def create_order(self, amount_paise: int, currency: str, receipt: str) -> str:
        return f"order_mock_{uuid.uuid4().hex[:14]}"

    def verify_signature(self, provider_order_id: str, provider_payment_id: str, signature: str) -> bool:
        return hmac.compare_digest(self._sign(provider_order_id, provider_payment_id), signature or "")

    def public_config(self) -> dict:
        return {"key_id": "mock_key"}

    def simulate_payment(self, provider_order_id: str) -> tuple[str, str]:
        """Mock-only: the 'customer paid on the gateway' step. Returns (payment_id, signature)."""
        payment_id = f"pay_mock_{uuid.uuid4().hex[:14]}"
        return payment_id, self._sign(provider_order_id, payment_id)
