from abc import ABC, abstractmethod


class PaymentProvider(ABC):
    """What the rest of the app needs from a payment gateway.

    To add Razorpay later: create razorpay.py with a class implementing these
    methods (create_order -> POST /v1/orders, verify_signature -> HMAC-SHA256 of
    "order_id|payment_id" with the key secret, refund -> POST /v1/payments/:id/refund),
    register it in get_provider(), and load Razorpay's checkout.js in the frontend
    PaymentCheckout component. Routes, tables and admin pages stay the same."""

    name: str

    @abstractmethod
    def create_order(self, amount_paise: int, currency: str, receipt: str) -> str:
        """Create the gateway-side order and return its id."""

    @abstractmethod
    def verify_signature(self, provider_order_id: str, provider_payment_id: str, signature: str) -> bool:
        """True only if the signature proves the gateway confirmed this payment."""

    @abstractmethod
    def public_config(self) -> dict:
        """Safe-to-share values the browser needs (e.g. the Razorpay key id)."""
