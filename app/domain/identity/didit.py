"""Didit client: opens a hosted identity check and reads its result."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from collections.abc import Mapping
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from core.logging import get_logger

logger = get_logger(__name__)

BASE = "https://verification.didit.me/v3"


MAX_AGE_SECONDS = 300


def _canonical(value: Any) -> Any:
    """Didit signs whole floats as integers."""
    if isinstance(value, dict):
        return {k: _canonical(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_canonical(v) for v in value]
    return int(value) if isinstance(value, float) and value.is_integer() else value


def signed_by_didit(raw: bytes, headers: Mapping[str, str], secret: str) -> bool:
    """Check X-Signature-V2, or X-Signature over the exact bytes."""
    try:
        fresh = abs(time.time() - int(headers.get("x-timestamp") or "")) <= (
            MAX_AGE_SECONDS
        )
        text = json.dumps(
            _canonical(json.loads(raw)),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode()
    except ValueError:
        return False

    def matches(name: str, body: bytes) -> bool:
        want = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest().encode()
        # "-Previous" is sent for a day after the secret is changed.
        return any(
            hmac.compare_digest((headers.get(header) or "").encode(), want)
            for header in (name, f"{name}-previous")
        )

    return fresh and (matches("x-signature-v2", text) or matches("x-signature", raw))


class DiditClient:
    def __init__(self, *, api_key: str, workflow_id: str) -> None:
        if not api_key or not workflow_id:
            raise ValueError("Didit API key and workflow are required")
        self._key = api_key
        self._workflow = workflow_id

    def _request(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        req = Request(  # noqa: S310  (fixed https host)
            f"{BASE}{path}",
            data=json.dumps(body).encode() if body is not None else None,
            headers={
                "x-api-key": self._key,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method=method,
        )
        try:
            with urlopen(req, timeout=15) as resp:  # noqa: S310
                parsed = json.loads(resp.read().decode("utf-8"))
        except HTTPError as exc:
            # The status only: an answer may describe a person.
            logger.warning("didit_http_error", status=exc.code, method=method)
            raise RuntimeError(f"Didit HTTP {exc.code}") from exc
        except (URLError, OSError, ValueError) as exc:
            logger.warning("didit_failed", error_type=type(exc).__name__)
            raise RuntimeError("Didit is not reachable") from exc
        if not isinstance(parsed, dict):
            raise RuntimeError("Didit gave no usable answer")
        return parsed

    def open_session(self, *, user_id: str, return_url: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/session/",
            {
                "workflow_id": self._workflow,
                "vendor_data": user_id,
                "callback": return_url,
                "callback_method": "both",
            },
        )

    def decision(self, session_id: str) -> dict[str, Any]:
        return self._request("GET", f"/session/{session_id}/decision/")
