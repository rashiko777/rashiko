"""Payment gateway port: what the order flow needs from Razorpay (or Stripe later, or a fake).

Signatures follow Razorpay's scheme (HMAC-SHA256, hex):
* checkout success: HMAC(key_secret, f"{gateway_order_id}|{payment_id}")
* webhook:          HMAC(webhook_secret, raw request body), header ``X-Razorpay-Signature``
"""

import hashlib
import hmac
import json
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Protocol


class PaymentEventKind(StrEnum):
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"
    IGNORED = "ignored"


@dataclass(frozen=True)
class GatewayOrder:
    gateway_order_id: str
    amount: int
    currency: str


@dataclass(frozen=True)
class PaymentEvent:
    """A verified webhook, reduced to what we need. No payer details (email/phone) are kept."""

    event_id: str
    kind: PaymentEventKind
    gateway_order_id: str | None = None
    payment_id: str | None = None
    amount: int | None = None
    currency: str | None = None


@dataclass(frozen=True)
class CapturedPayment:
    """A payment the gateway holds as captured for one of our gateway orders."""

    payment_id: str
    amount: int
    currency: str


class SignatureError(ValueError):
    """A webhook or checkout response whose signature does not verify."""


class GatewayError(RuntimeError):
    """The gateway could not be reached or refused the request."""


class PaymentGateway(Protocol):
    name: str
    public_key: str
    """Given to the browser for the checkout widget (never secret)."""

    def create_order(self, *, amount: int, currency: str, receipt: str) -> GatewayOrder: ...

    def verify_checkout(self, gateway_order_id: str, payment_id: str, signature: str) -> None:
        """Raise :class:`SignatureError` unless the browser's success response is genuine."""
        ...

    def parse_webhook(self, body: bytes, signature: str, event_id: str) -> PaymentEvent:
        """Verify and interpret a webhook. Raise :class:`SignatureError` if not genuine."""
        ...

    def find_captured_payment(self, gateway_order_id: str) -> CapturedPayment | None:
        """Ask the gateway directly (reconciliation, when a confirmation may have been lost).
        Raise :class:`GatewayError` if it cannot be reached."""
        ...


def hmac_hex(secret: str, message: bytes) -> str:
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def check_signature(secret: str, message: bytes, signature: str) -> None:
    if not hmac.compare_digest(hmac_hex(secret, message), signature.strip().lower()):
        raise SignatureError("signature does not match")


def interpret_razorpay_event(event_id: str, payload: dict[str, Any]) -> PaymentEvent:
    """Razorpay webhook JSON -> PaymentEvent (order.paid, payment.captured, payment.failed,
    refund.processed). For a refund, ``amount`` is the amount refunded."""
    event = payload.get("event")
    payment = payload.get("payload", {}).get("payment", {}).get("entity", {})
    if event == "refund.processed":
        refund = payload.get("payload", {}).get("refund", {}).get("entity", {})
        return PaymentEvent(
            event_id=event_id,
            kind=PaymentEventKind.REFUNDED,
            gateway_order_id=payment.get("order_id"),
            payment_id=refund.get("payment_id") or payment.get("id"),
            amount=refund.get("amount"),
            currency=refund.get("currency") or payment.get("currency"),
        )
    if event in ("order.paid", "payment.captured"):
        kind = PaymentEventKind.PAID
    elif event == "payment.failed":
        kind = PaymentEventKind.FAILED
    else:
        return PaymentEvent(event_id=event_id, kind=PaymentEventKind.IGNORED)
    return PaymentEvent(
        event_id=event_id,
        kind=kind,
        gateway_order_id=payment.get("order_id"),
        payment_id=payment.get("id"),
        amount=payment.get("amount"),
        currency=payment.get("currency"),
    )


def parse_json(body: bytes) -> dict[str, Any]:
    try:
        value = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SignatureError("webhook body is not JSON") from exc
    if not isinstance(value, dict):
        raise SignatureError("webhook body is not a JSON object")
    return value
