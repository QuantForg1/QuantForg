"""Flutterwave v3 client: hosted checkout for mobile money and cards.

Live keys only. A test key answers "successful" for payments that moved no
money, so it is refused here rather than credited to a wallet.
"""

from __future__ import annotations

import json
from decimal import ROUND_UP, Decimal
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from core.logging import get_logger

logger = get_logger(__name__)

BASE = "https://api.flutterwave.com/v3"


def is_live_key(key: str) -> bool:
    return key.startswith("FLWSECK-")


class FlutterwaveClient:
    def __init__(self, secret_key: str) -> None:
        if not is_live_key(secret_key):
            raise ValueError("A live Flutterwave secret key is required")
        self._key = secret_key

    def _request(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        req = Request(  # noqa: S310  (fixed https host)
            f"{BASE}{path}",
            data=json.dumps(body).encode() if body is not None else None,
            headers={
                "Authorization": f"Bearer {self._key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method=method,
        )
        try:
            with urlopen(req, timeout=20) as resp:  # noqa: S310
                parsed = json.loads(resp.read().decode("utf-8"))
        except HTTPError as exc:
            route = path.split("?")[0]
            logger.warning("flutterwave_http_error", status=exc.code, path=route)
            raise RuntimeError(f"Flutterwave HTTP {exc.code}") from exc
        except (URLError, OSError, ValueError) as exc:
            logger.warning("flutterwave_failed", error_type=type(exc).__name__)
            raise RuntimeError("Flutterwave is not reachable") from exc
        data = parsed.get("data") if isinstance(parsed, dict) else None
        if not isinstance(data, dict) or parsed.get("status") != "success":
            raise RuntimeError("Flutterwave refused the request")
        return data

    def price(self, usd: Decimal, currency: str) -> Decimal:
        """What a client pays in ``currency`` for ``usd``, in whole units."""
        if currency == "USD":
            return usd
        query = urlencode(
            {
                "amount": f"{usd}",
                "destination_currency": "USD",
                "source_currency": currency,
            }
        )
        data = self._request("GET", f"/transfers/rates?{query}")
        source = data.get("source") or {}
        cost = Decimal(str(source.get("amount") or 0))
        rate = Decimal(str(data.get("rate") or 0))
        # Both numbers must tell the same story before anyone is charged.
        if (
            source.get("currency") != currency
            or cost <= 0
            or abs(cost * rate - usd) > usd * Decimal("0.02")
        ):
            raise RuntimeError("Flutterwave gave no usable rate")
        return cost.quantize(Decimal(1), rounding=ROUND_UP)

    def checkout(self, body: dict[str, Any]) -> str:
        link = str(self._request("POST", "/payments", body).get("link") or "")
        if not link.startswith("https://"):
            raise RuntimeError("Flutterwave returned no checkout link")
        return link

    def find(self, reference: str) -> dict[str, Any] | None:
        """The transaction for a reference, None when nobody has paid yet."""
        query = urlencode({"tx_ref": reference})
        try:
            return self._request("GET", f"/transactions/verify_by_reference?{query}")
        except RuntimeError as exc:
            if str(exc) in ("Flutterwave HTTP 400", "Flutterwave HTTP 404"):
                return None
            raise
