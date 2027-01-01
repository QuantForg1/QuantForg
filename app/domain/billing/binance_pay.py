"""Binance Pay merchant client: opens an order and asks what happened to it."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from decimal import Decimal
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from core.logging import get_logger

logger = get_logger(__name__)

BASE = "https://bpay.binanceapi.com"


# Binance answers 451 or 403 to servers in places it does not serve.
BLOCKED = (403, 451)
RECHECK_SECONDS = 600
_reach = {"at": 0.0, "ok": 0.0}


ORDER_NOT_FOUND = "400202"


class BinanceRefused(RuntimeError):
    def __init__(self, code: str) -> None:
        super().__init__(f"Binance Pay refused the request ({code})")
        self.code = code


def _turn_off() -> None:
    _reach.update(at=time.monotonic(), ok=0.0)


def reachable() -> bool:
    """Whether Binance Pay serves this server; asked at most every ten minutes."""
    now = time.monotonic()
    if _reach["at"] and now - _reach["at"] < RECHECK_SECONDS:
        return bool(_reach["ok"])
    req = Request(  # noqa: S310  (fixed https host)
        f"{BASE}/binancepay/openapi/certificates",
        data=b"{}",
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(req, timeout=5):  # noqa: S310
            ok = True
    except HTTPError as exc:
        ok = exc.code not in BLOCKED
    except OSError:
        ok = False
    if not ok:
        logger.warning("binance_pay_not_reachable_from_here")
    _reach.update(at=now, ok=float(ok))
    return ok


def trade_no(reference: str) -> str:
    """Binance takes letters and digits only."""
    return "".join(c for c in reference if c.isalnum())


class BinancePayClient:
    def __init__(self, *, api_key: str, secret_key: str) -> None:
        if not api_key or not secret_key:
            raise ValueError("Binance Pay keys are required")
        self._key = api_key
        self._secret = secret_key.encode()

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        raw = json.dumps(body, separators=(",", ":"))
        stamp, nonce = str(int(time.time() * 1000)), secrets.token_hex(16)
        signed = f"{stamp}\n{nonce}\n{raw}\n".encode()
        digest = hmac.new(self._secret, signed, hashlib.sha512).hexdigest()
        req = Request(  # noqa: S310  (fixed https host)
            f"{BASE}{path}",
            data=raw.encode(),
            headers={
                "Content-Type": "application/json",
                "BinancePay-Timestamp": stamp,
                "BinancePay-Nonce": nonce,
                "BinancePay-Certificate-SN": self._key,
                "BinancePay-Signature": digest.upper(),
            },
            method="POST",
        )
        try:
            with urlopen(req, timeout=20) as resp:  # noqa: S310
                parsed = json.loads(resp.read().decode("utf-8"))
        except HTTPError as exc:
            if exc.code in BLOCKED:
                _turn_off()
            # Binance explains a refusal in the body, also with HTTP 400.
            try:
                parsed = json.loads(exc.read().decode("utf-8"))
            except (OSError, ValueError):
                parsed = None
            if not isinstance(parsed, dict) or "code" not in parsed:
                logger.warning("binance_pay_failed", path=path, status=exc.code)
                raise RuntimeError("Binance Pay is not reachable") from exc
        except (URLError, OSError, ValueError) as exc:
            logger.warning("binance_pay_failed", path=path)
            raise RuntimeError("Binance Pay is not reachable") from exc
        data = parsed.get("data") if isinstance(parsed, dict) else None
        if not isinstance(data, dict) or parsed.get("status") != "SUCCESS":
            reply = parsed if isinstance(parsed, dict) else {}
            code = str(reply.get("code") or "")[:20]
            logger.warning(
                "binance_pay_refused",
                path=path,
                code=code,
                reason=str(reply.get("errorMessage") or "")[:160],
            )
            raise BinanceRefused(code)
        return data

    def open_order(
        self, *, reference: str, usdt: Decimal, return_url: str, webhook_url: str
    ) -> str:
        data = self._post(
            "/binancepay/openapi/v3/order",
            {
                "env": {"terminalType": "WEB"},
                "merchantTradeNo": trade_no(reference),
                "orderAmount": float(usdt),
                "currency": "USDT",
                "description": "QuantForg wallet deposit",
                "goodsDetails": [
                    {
                        "goodsType": "02",
                        "goodsCategory": "Z000",
                        "referenceGoodsId": "wallet",
                        "goodsName": "Wallet deposit",
                    }
                ],
                "returnUrl": return_url,
                "cancelUrl": return_url,
                "webhookUrl": webhook_url,
            },
        )
        link = str(data.get("universalUrl") or data.get("checkoutUrl") or "")
        if not link.startswith("https://"):
            raise RuntimeError("Binance Pay returned no payment link")
        return link

    def find_order(self, reference: str) -> dict[str, Any]:
        try:
            return self._post(
                "/binancepay/openapi/v2/order/query",
                {"merchantTradeNo": trade_no(reference)},
            )
        except BinanceRefused as exc:
            # We may open orders but not see whether they were paid. Stop
            # offering the method: nobody should pay what we cannot confirm.
            if exc.code != ORDER_NOT_FOUND:
                _turn_off()
            raise
