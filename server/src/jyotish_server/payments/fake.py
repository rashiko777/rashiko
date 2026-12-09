"""A local stand-in for Razorpay: same signature scheme, no network, no money.

Used by tests and local development (``PAYMENT_GATEWAY=fake``). Refused in production.
:meth:`FakeGateway.simulate_payment` produces exactly what Razorpay would send, signed, so the
real verification code runs end to end.
"""

import json
import secrets
import uuid

from jyotish_server.payments.gateway import (
    CapturedPayment,
    GatewayOrder,
    PaymentEvent,
    check_signature,
    hmac_hex,
    interpret_razorpay_event,
    parse_json,
)


class FakeGateway:
    name = "fake"
    public_key = "fake_public_key"

    def __init__(
        self, key_secret: str = "fake-key-secret", webhook_secret: str = "fake-webhook-secret"
    ) -> None:
        self._key_secret = key_secret
        self._webhook_secret = webhook_secret
        self.orders: dict[str, GatewayOrder] = {}
        self.captured: dict[str, CapturedPayment] = {}
        """Payments taken, by gateway order (what a reconciliation lookup finds)."""

    def create_order(self, *, amount: int, currency: str, receipt: str) -> GatewayOrder:
        order = GatewayOrder(f"order_fake_{uuid.uuid4().hex[:14]}", amount, currency)
        self.orders[order.gateway_order_id] = order
        return order

    def find_captured_payment(self, gateway_order_id: str) -> CapturedPayment | None:
        return self.captured.get(gateway_order_id)

    def simulate_capture(self, gateway_order_id: str) -> CapturedPayment:
        """The customer paid, but neither the browser nor the webhook told us (a lost
        confirmation): only reconciliation can find it."""
        order = self.orders[gateway_order_id]
        payment = CapturedPayment(f"pay_fake_{secrets.token_hex(7)}", order.amount, order.currency)
        self.captured[gateway_order_id] = payment
        return payment

    def verify_checkout(self, gateway_order_id: str, payment_id: str, signature: str) -> None:
        check_signature(self._key_secret, f"{gateway_order_id}|{payment_id}".encode(), signature)

    def parse_webhook(self, body: bytes, signature: str, event_id: str) -> PaymentEvent:
        check_signature(self._webhook_secret, body, signature)
        return interpret_razorpay_event(event_id, parse_json(body))

    # ----------------------------------------------------------------- simulation helpers

    def checkout_response(self, gateway_order_id: str) -> dict[str, str]:
        """What Razorpay Checkout hands the browser after a successful payment."""
        payment_id = f"pay_fake_{secrets.token_hex(7)}"
        signature = hmac_hex(self._key_secret, f"{gateway_order_id}|{payment_id}".encode())
        return {"payment_id": payment_id, "signature": signature}

    def simulate_webhook(
        self,
        gateway_order_id: str,
        *,
        event: str = "payment.captured",
        amount: int | None = None,
        currency: str | None = None,
    ) -> tuple[bytes, str, str]:
        """(body, signature header, event id header) as Razorpay would send them."""
        order = self.orders.get(gateway_order_id)
        payment_id = f"pay_fake_{secrets.token_hex(7)}"
        full = order.amount if order else 0
        refund = event.startswith("refund.")
        paid = full if refund or amount is None else amount
        state = {"payment.failed": "failed", "refund.processed": "refunded"}.get(event, "captured")
        payload: dict[str, object] = {"payment": {"entity": {
            "id": payment_id,
            "order_id": gateway_order_id,
            "amount": paid,
            "currency": currency or (order.currency if order else "INR"),
            "status": state,
            "email": "payer@example.com",  # real webhooks include payer details: never stored
        }}}  # fmt: skip
        if event.startswith("refund."):
            payload["refund"] = {"entity": {
                "id": f"rfnd_fake_{secrets.token_hex(7)}",
                "payment_id": payment_id,
                "amount": amount if amount is not None else full,
                "currency": currency or (order.currency if order else "INR"),
            }}  # fmt: skip
        body = json.dumps({"entity": "event", "event": event, "payload": payload}).encode()
        return body, hmac_hex(self._webhook_secret, body), f"evt_fake_{secrets.token_hex(8)}"
