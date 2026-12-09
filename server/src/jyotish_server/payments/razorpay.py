"""Razorpay adapter (https://razorpay.com/docs/api/orders/). Amounts are in paise."""

import httpx

from jyotish_server.payments.gateway import (
    CapturedPayment,
    GatewayError,
    GatewayOrder,
    PaymentEvent,
    check_signature,
    interpret_razorpay_event,
    parse_json,
)

API_BASE = "https://api.razorpay.com/v1"


class RazorpayGateway:
    name = "razorpay"

    def __init__(
        self,
        key_id: str,
        key_secret: str,
        webhook_secret: str,
        *,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.public_key = key_id
        self._key_secret = key_secret
        self._webhook_secret = webhook_secret
        self._http = httpx.Client(
            base_url=API_BASE, auth=(key_id, key_secret), timeout=15.0, transport=transport
        )

    def __repr__(self) -> str:
        return f"RazorpayGateway(key_id={self.public_key!r}, secrets=<hidden>)"

    def create_order(self, *, amount: int, currency: str, receipt: str) -> GatewayOrder:
        try:
            response = self._http.post(
                "/orders", json={"amount": amount, "currency": currency, "receipt": receipt}
            )
        except httpx.HTTPError as exc:
            raise GatewayError(f"Razorpay unreachable: {type(exc).__name__}") from exc
        if response.status_code != 200:
            raise GatewayError(
                f"Razorpay refused the order (HTTP {response.status_code}: {_reason(response)})"
            )
        data = response.json()
        if data.get("amount") != amount or data.get("currency") != currency:
            raise GatewayError("Razorpay returned a different amount or currency")
        return GatewayOrder(gateway_order_id=data["id"], amount=amount, currency=currency)

    def find_captured_payment(self, gateway_order_id: str) -> CapturedPayment | None:
        try:
            response = self._http.get(f"/orders/{gateway_order_id}/payments")
        except httpx.HTTPError as exc:
            raise GatewayError(f"Razorpay unreachable: {type(exc).__name__}") from exc
        if response.status_code != 200:
            raise GatewayError(
                f"Razorpay refused the lookup (HTTP {response.status_code}: {_reason(response)})"
            )
        for item in response.json().get("items", []):
            if item.get("status") == "captured":
                return CapturedPayment(item["id"], int(item["amount"]), str(item["currency"]))
        return None

    def verify_checkout(self, gateway_order_id: str, payment_id: str, signature: str) -> None:
        check_signature(self._key_secret, f"{gateway_order_id}|{payment_id}".encode(), signature)

    def parse_webhook(self, body: bytes, signature: str, event_id: str) -> PaymentEvent:
        check_signature(self._webhook_secret, body, signature)
        return interpret_razorpay_event(event_id, parse_json(body))


def _reason(response: httpx.Response) -> str:
    """Razorpay's own error description (never contains our keys), e.g. "Authentication failed"."""
    try:
        error = response.json().get("error", {})
    except ValueError:
        return "no details"
    description = str(error.get("description") or "no details")
    return description[:200]
