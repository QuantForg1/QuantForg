"""Didit client: opens a hosted identity check and reads its result."""

from __future__ import annotations

import json
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from core.logging import get_logger

logger = get_logger(__name__)

BASE = "https://verification.didit.me/v3"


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
