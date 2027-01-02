"""Opens an MT5 demo account on a broker's own demo server.

MT5 itself has no public way to do this, so MetaApi does what the MT5 app's
"Open a demo account" form does. The login and passwords come from the broker.
"""

from __future__ import annotations

import json
import time
import uuid
from typing import Any, NamedTuple
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from core.logging import get_logger

logger = get_logger(__name__)

URL = (
    "https://mt-provisioning-api-v1.agiliumtrade.agiliumtrade.ai"
    "/users/current/provisioning-profiles/default/mt5-demo-accounts"
)
WAIT_SECONDS = 60.0
_sleep = time.sleep  # replaced in tests


class OpenedAccount(NamedTuple):
    login: str
    password: str
    investor_password: str
    server: str


class DemoOpener:
    def __init__(
        self, *, token: str, server: str, account_type: str, company: str
    ) -> None:
        if not (token and server and account_type and company):
            raise ValueError("Demo accounts need a token, server, type and company")
        self._token = token
        self._type = account_type
        self.server = server
        self.company = company

    def _post(self, body: dict[str, Any], transaction: str) -> tuple[int, Any]:
        req = Request(
            URL,
            data=json.dumps(body).encode(),
            headers={
                "auth-token": self._token,
                "transaction-id": transaction,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(req, timeout=30) as resp:  # noqa: S310  (fixed https host)
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except HTTPError as exc:
            # The status only: an answer may repeat what the person typed.
            logger.warning("demo_account_http_error", status=exc.code)
            raise RuntimeError(f"HTTP {exc.code}") from exc
        except (URLError, OSError, ValueError) as exc:
            logger.warning("demo_account_failed", error_type=type(exc).__name__)
            raise RuntimeError("not reachable") from exc

    def open(
        self, *, name: str, email: str, phone: str, balance: int, leverage: int
    ) -> OpenedAccount:
        body = {
            "accountType": self._type,
            "serverName": self.server,
            "keywords": [self.company],
            "name": name,
            "email": email,
            "phone": phone,
            "balance": balance,
            "leverage": leverage,
        }
        # The same id again asks for the same account, never a second one.
        transaction = uuid.uuid4().hex
        deadline = time.monotonic() + WAIT_SECONDS
        status, answer = self._post(body, transaction)
        while status == 202:
            if time.monotonic() >= deadline:
                raise RuntimeError("too slow")
            _sleep(3)
            status, answer = self._post(body, transaction)
        account = answer if isinstance(answer, dict) else {}
        login = str(account.get("login") or "")
        password = str(account.get("password") or "")
        if not login.isdigit() or not password:
            raise RuntimeError("no account in the answer")
        return OpenedAccount(
            login=login,
            password=password,
            investor_password=str(account.get("investorPassword") or ""),
            server=str(account.get("serverName") or self.server),
        )
