"""Direct MT5 connection: broker, server, login and password.

Two providers, chosen by Railway variables:

* "self" (free, QF_READER_TOKEN): QuantForg's own MT5 terminal on a Windows
  machine (services/mt5_reader_agent) logs into each account in turn with
  the investor password and reports account state, positions and deals.
  The password is stored encrypted (AES-256-GCM with the app secret) and
  sent to the reader only inside a short-lived sealed envelope.
* "metaapi" (paid per account, METAAPI_TOKEN): a cloud MT5 provider runs
  the terminal; QuantForg keeps only the provider's account id.

With the investor password the link is read-only by the broker's own rules.
QuantForg never sends orders through either provider.
"""

from __future__ import annotations

import asyncio
import os
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

from core.logging import get_logger

logger = get_logger(__name__)

PROVISIONING = "https://mt-provisioning-api-v1.agiliumtrade.agiliumtrade.ai"
CLIENT = "https://mt-client-api-v1.{region}.agiliumtrade.ai"
DEFAULT_REGION = "new-york"
HISTORY_DAYS = 365
MAX_DIRECT_PER_USER = 3
MAX_DIRECT_SELF = 10
SEAL_TTL_S = 300
SYNC_EVERY_S = 60.0
_CONCURRENCY = 5
_LAST_LINK: dict[str, list[float]] = {}
_sleep = asyncio.sleep  # replaced in tests


class BrokerSyncError(Exception):
    def __init__(self, code: str, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


def token() -> str:
    return os.environ.get("METAAPI_TOKEN", "").strip()


def reader_token() -> str:
    return os.environ.get("QF_READER_TOKEN", "").strip()


def provider() -> str | None:
    """'self' (free reader) wins when configured, else 'metaapi', else None."""
    if len(reader_token()) >= 24:
        return "self"
    if token():
        return "metaapi"
    return None


def reader_online(now: datetime | None = None) -> bool:
    """The reader polls every few seconds; quiet for 3 minutes = offline."""
    at = READER_SEEN.get("at")
    if not at:
        return False
    when = datetime.fromisoformat(str(at))
    return (now or datetime.now(UTC)) - when < timedelta(minutes=3)


def available() -> bool:
    """Shown to customers only when it can actually read their account."""
    p = provider()
    if p == "self":
        return reader_online()
    return p == "metaapi"


def _headers() -> dict[str, str]:
    return {"auth-token": token(), "Accept": "application/json"}


def _error_from(resp: httpx.Response) -> BrokerSyncError:
    try:
        body = resp.json()
    except ValueError:
        body = {}
    details = body.get("details")
    code = ""
    if isinstance(details, dict):
        code = str(details.get("code") or "")
    elif isinstance(details, str):
        code = details
    text = str(body.get("message") or "")
    if code == "E_AUTH" or "E_AUTH" in text:
        return BrokerSyncError(
            "auth",
            "The broker rejected this login, password or server. Check them "
            "(the investor password works) and try again.",
            422,
        )
    if code == "E_SRV_NOT_FOUND" or "E_SRV_NOT_FOUND" in text:
        hint = ""
        if isinstance(details, dict):
            names: list[str] = []
            for v in (details.get("serversByBrokers") or {}).values():
                names += [str(x) for x in (v or [])]
            if names:
                hint = " Did you mean: " + ", ".join(names[:5]) + "?"
        return BrokerSyncError(
            "server",
            "That server name was not found. Copy it exactly from MT5 "
            "(File > Login to Trade Account)." + hint,
            422,
        )
    if code == "E_SERVER_TIMEZONE":
        return BrokerSyncError(
            "busy",
            "The broker's server could not be checked. Try again in a few minutes.",
            503,
        )
    if resp.status_code in (401, 403):
        logger.error("broker_sync_provider_auth_failed", status=resp.status_code)
        return BrokerSyncError(
            "provider", "Direct connection is not available right now.", 503
        )
    if resp.status_code == 429:
        return BrokerSyncError("busy", "Too many requests. Try again in a minute.", 429)
    return BrokerSyncError(
        "provider", "The connection could not be completed. Please try again.", 502
    )


class MetaApiClient:
    """Tiny REST client for the provisioning and trading-terminal APIs."""

    def __init__(self, http: httpx.AsyncClient | None = None) -> None:
        self._http = http

    async def _req(self, method: str, url: str, **kw: Any) -> httpx.Response:
        if self._http is not None:
            return await self._http.request(method, url, headers=_headers(), **kw)
        async with httpx.AsyncClient(timeout=30.0) as http:
            return await http.request(method, url, headers=_headers(), **kw)

    async def create_account(
        self, *, name: str, login: str, password: str, server: str, wait_s: float = 90.0
    ) -> str:
        txn = uuid.uuid4().hex
        body = {
            "name": name[:60],
            "type": "cloud-g2",
            "login": login,
            "password": password,
            "server": server,
            "platform": "mt5",
            "magic": 0,
            "manualTrades": True,
        }
        deadline = time.monotonic() + wait_s
        while True:
            r = await self._post_txn(body, txn)
            if r.status_code in (200, 201):
                return str(r.json()["id"])
            if r.status_code == 202 and time.monotonic() < deadline:
                await _sleep(
                    min(10.0, max(2.0, float(r.headers.get("retry-after") or 5)))
                )
                continue
            if r.status_code == 202:
                raise BrokerSyncError(
                    "slow",
                    "The broker is slow to answer. Try again in a few minutes.",
                    504,
                )
            raise _error_from(r)

    async def _post_txn(self, body: dict[str, Any], txn: str) -> httpx.Response:
        headers = {**_headers(), "transaction-id": txn}
        url = f"{PROVISIONING}/users/current/accounts"
        if self._http is not None:
            return await self._http.post(url, json=body, headers=headers)
        async with httpx.AsyncClient(timeout=60.0) as http:
            return await http.post(url, json=body, headers=headers)

    async def get_account(self, account_id: str) -> dict[str, Any]:
        r = await self._req(
            "GET", f"{PROVISIONING}/users/current/accounts/{account_id}"
        )
        if r.status_code != 200:
            raise _error_from(r)
        data: dict[str, Any] = r.json()
        return data

    async def remove_account(self, account_id: str) -> None:
        r = await self._req(
            "DELETE",
            f"{PROVISIONING}/users/current/accounts/{account_id}",
            params={"executeForAllReplicas": "true"},
        )
        if r.status_code not in (200, 202, 204, 404):
            raise _error_from(r)

    async def _client_get(self, region: str, path: str, **params: Any) -> Any:
        url = CLIENT.format(region=region or DEFAULT_REGION) + path
        r = await self._req("GET", url, params=params or None)
        if r.status_code != 200:
            raise _error_from(r)
        return r.json()

    async def account_information(self, account_id: str, region: str) -> dict[str, Any]:
        data: dict[str, Any] = await self._client_get(
            region, f"/users/current/accounts/{account_id}/account-information"
        )
        return data

    async def positions(self, account_id: str, region: str) -> list[dict[str, Any]]:
        data = await self._client_get(
            region, f"/users/current/accounts/{account_id}/positions"
        )
        return data if isinstance(data, list) else []

    async def deals(
        self,
        account_id: str,
        region: str,
        start: datetime,
        end: datetime,
        max_items: int = 20000,
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        offset = 0
        s = start.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        e = end.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        while offset < max_items:
            page = await self._client_get(
                region,
                f"/users/current/accounts/{account_id}/history-deals/time/{s}/{e}",
                offset=offset,
                limit=1000,
            )
            items = page if isinstance(page, list) else page.get("deals", [])
            out += items
            if len(items) < 1000:
                break
            offset += 1000
        return out


# --------------------------------------------------------------- mapping


def _f(v: Any) -> float:
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def deals_to_trades(deals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fully closed positions as journal trades (one row per position)."""
    by_pos: dict[str, list[dict[str, Any]]] = {}
    for d in deals:
        t = str(d.get("type") or "")
        if t not in ("DEAL_TYPE_BUY", "DEAL_TYPE_SELL") or not d.get("positionId"):
            continue
        by_pos.setdefault(str(d["positionId"]), []).append(d)
    out: list[dict[str, Any]] = []
    for pid, ds in by_pos.items():
        ds.sort(key=lambda x: str(x.get("time")))
        ins = [d for d in ds if d.get("entryType") == "DEAL_ENTRY_IN"]
        outs = [
            d
            for d in ds
            if d.get("entryType")
            in ("DEAL_ENTRY_OUT", "DEAL_ENTRY_OUT_BY", "DEAL_ENTRY_INOUT")
        ]
        if not ins or not outs:
            continue
        vin = sum(_f(d.get("volume")) for d in ins)
        vout = sum(_f(d.get("volume")) for d in outs)
        if vout + 1e-9 < vin:
            continue  # still partly open
        first = ins[0]
        side = "buy" if first.get("type") == "DEAL_TYPE_BUY" else "sell"
        close_px = sum(_f(d.get("price")) * _f(d.get("volume")) for d in outs) / (
            vout or 1
        )
        sl = next(
            (
                d.get("stopLoss")
                for d in reversed(outs)
                if d.get("stopLoss") is not None
            ),
            None,
        )
        out.append(
            {
                "ticket": pid,
                "symbol": str(first.get("symbol") or "").upper(),
                "side": side,
                "volume": round(vin, 2),
                "open_time": str(first.get("time")),
                "open_price": _f(first.get("price")),
                "close_time": str(outs[-1].get("time")),
                "close_price": round(close_px, 5),
                "sl": sl,
                "tp": None,
                "commission": round(sum(_f(d.get("commission")) for d in ds), 2),
                "swap": round(sum(_f(d.get("swap")) for d in ds), 2),
                "profit": round(sum(_f(d.get("profit")) for d in ds), 2),
            }
        )
    return out


def state_payload(
    info: dict[str, Any], positions: list[dict[str, Any]]
) -> dict[str, Any]:
    open_pl = sum(_f(p.get("profit")) for p in positions)
    return {
        "account": {
            "login": info.get("login"),
            "server": info.get("server"),
            "company": info.get("broker"),
            "currency": info.get("currency"),
            "trade_mode": info.get("type"),
            "balance": info.get("balance"),
            "equity": info.get("equity"),
            "margin": info.get("margin"),
            "profit": round(open_pl, 2),
        },
        "positions": [
            {
                "ticket": p.get("id"),
                "symbol": p.get("symbol"),
                "side": "buy" if p.get("type") == "POSITION_TYPE_BUY" else "sell",
                "volume": p.get("volume"),
                "open_price": p.get("openPrice"),
                "sl": p.get("stopLoss"),
                "tp": p.get("takeProfit"),
                "profit": p.get("profit"),
                "open_time": p.get("time"),
            }
            for p in positions
        ],
    }


def _day_start_balance(
    user_id: str, account_id: str, balance: float, now: datetime
) -> float:
    """Balance at 00:00 UTC = current balance minus today's closed results."""
    from app.application.services import qf_connect as qc

    today = now.astimezone(UTC).date().isoformat()
    net_today = sum(
        float(t["net"])
        for t in qc.list_trades(user_id, account_id=account_id, days=2)
        if str(t["close_time"])[:10] == today
    )
    return round(balance - net_today, 2)


# ------------------------------------------------------------------- flows


def _rate_ok(user_id: str) -> bool:
    now = time.monotonic()
    hits = [t for t in _LAST_LINK.get(user_id, []) if now - t < 3600]
    if len(hits) >= 6:
        return False
    hits.append(now)
    _LAST_LINK[user_id] = hits
    return True


async def link(
    user_id: str,
    *,
    label: str,
    login: str,
    password: str,
    server: str,
    client: MetaApiClient | None = None,
) -> dict[str, Any]:
    from app.application.services import qf_connect as qc

    if not available():
        raise BrokerSyncError(
            "unavailable",
            "Direct connection is not switched on yet. "
            "Use the QuantForg Connect app for now.",
            503,
        )
    login = login.strip()
    server = server.strip()
    if not login.isdigit() or not 3 <= len(login) <= 16:
        raise BrokerSyncError("login", "The login is the account number (digits only).")
    if not 2 <= len(server) <= 80:
        raise BrokerSyncError("server", "Choose or type the exact MT5 server name.")
    if not 4 <= len(password) <= 64:
        raise BrokerSyncError("password", "Enter the account password.")
    existing = await asyncio.to_thread(qc.list_accounts, user_id)
    limit = MAX_DIRECT_SELF if provider() == "self" else MAX_DIRECT_PER_USER
    if sum(1 for a in existing if a["source"] == "direct") >= limit:
        raise BrokerSyncError(
            "limit", f"You can connect up to {limit} accounts this way."
        )
    if any(
        a["source"] == "direct"
        and a.get("login") == login
        and (a.get("server") or "").lower() == server.lower()
        for a in existing
    ):
        raise BrokerSyncError("duplicate", "This account is already connected.")
    if not _rate_ok(user_id):
        raise BrokerSyncError("busy", "Too many attempts. Try again in an hour.", 429)
    if provider() == "self" and client is None:
        created = await asyncio.to_thread(
            qc.create_account,
            user_id,
            label or f"MT5 {login}",
            "direct",
            provider_region="self",
            login=login,
            server=server,
            secret_enc=encrypt_secret(password),
        )
        logger.info(
            "broker_sync_linked", user_id=user_id, server=server, provider="self"
        )
        return dict(created["account"])
    api = client or MetaApiClient()
    ref = await api.create_account(
        name=f"qf-{user_id[:8]}-{login}", login=login, password=password, server=server
    )
    region = DEFAULT_REGION
    try:
        region = str((await api.get_account(ref)).get("region") or DEFAULT_REGION)
    except BrokerSyncError:
        logger.warning("broker_sync_region_unknown")
    created = await asyncio.to_thread(
        qc.create_account,
        user_id,
        label or f"MT5 {login}",
        "direct",
        provider_ref=ref,
        provider_region=region,
        login=login,
        server=server,
    )
    logger.info("broker_sync_linked", user_id=user_id, server=server)
    return dict(created["account"])


async def unlink(
    account: dict[str, Any], *, client: MetaApiClient | None = None
) -> None:
    ref = account.get("provider_ref")
    if not ref or not available():
        return
    try:
        await (client or MetaApiClient()).remove_account(str(ref))
    except BrokerSyncError as exc:
        logger.warning("broker_sync_unlink_failed", code=exc.code)


async def sync_account(
    acc: dict[str, Any],
    *,
    client: MetaApiClient | None = None,
    now: datetime | None = None,
) -> str:
    """One sync of one direct account. Returns the new sync_status."""
    from app.application.services import qf_connect as qc

    now = now or datetime.now(UTC)
    api = client or MetaApiClient()
    ref = str(acc["provider_ref"])
    region = str(acc.get("provider_region") or DEFAULT_REGION)
    try:
        meta = await api.get_account(ref)
        state = str(meta.get("state") or "")
        conn = str(meta.get("connectionStatus") or "")
        if state in ("DEPLOYING", "UNDEPLOYED", "DRAFT") or conn in (
            "",
            "DISCONNECTED",
        ):
            if state == "UNDEPLOYED":
                await asyncio.to_thread(
                    qc.set_sync_state, acc["id"], "paused", "The connection is paused."
                )
                return "paused"
            await asyncio.to_thread(qc.set_sync_state, acc["id"], "connecting", None)
            return "connecting"
        if conn == "DISCONNECTED_FROM_BROKER":
            await asyncio.to_thread(
                qc.set_sync_state,
                acc["id"],
                "broker_offline",
                "The broker server is not answering, or the password was changed.",
            )
            return "broker_offline"
        info = await api.account_information(ref, region)
        positions = await api.positions(ref, region)
        since_raw = acc.get("history_synced_until")
        since = (
            (
                since_raw
                if isinstance(since_raw, datetime)
                else datetime.fromisoformat(str(since_raw))
            )
            - timedelta(days=2)
            if since_raw
            else now - timedelta(days=HISTORY_DAYS)
        )
        deals = await api.deals(ref, region, since, now + timedelta(minutes=1))
        trades = deals_to_trades(deals)
        user_id = str(acc["user_id"])
        for i in range(0, len(trades), qc.MAX_TRADES_PER_SYNC):
            await asyncio.to_thread(
                qc.upsert_trades,
                user_id,
                acc["id"],
                trades[i : i + qc.MAX_TRADES_PER_SYNC],
            )
        payload = state_payload(info, positions)
        bal = _f(info.get("balance"))
        payload["account"]["day_start_balance"] = await asyncio.to_thread(
            _day_start_balance, user_id, acc["id"], bal, now
        )
        await asyncio.to_thread(qc.apply_sync, acc, payload, now=now)
        await asyncio.to_thread(
            qc.set_sync_state, acc["id"], "ok", None, history_until=now
        )
        return "ok"
    except BrokerSyncError as exc:
        status = "auth_failed" if exc.code == "auth" else "error"
        await asyncio.to_thread(qc.set_sync_state, acc["id"], status, exc.message)
        return status
    except Exception as exc:
        logger.warning("broker_sync_failed", error=type(exc).__name__)
        await asyncio.to_thread(
            qc.set_sync_state, acc["id"], "error", "Temporary error. Retrying."
        )
        return "error"


async def run_once(*, client: MetaApiClient | None = None) -> int:
    from app.application.services import qf_connect as qc

    if not available():
        return 0
    accounts = await asyncio.to_thread(qc.direct_accounts)
    sem = asyncio.Semaphore(_CONCURRENCY)

    async def one(a: dict[str, Any]) -> str:
        async with sem:
            return await sync_account(a, client=client)

    results = await asyncio.gather(*(one(a) for a in accounts))
    return sum(1 for r in results if r == "ok")


async def sync_loop() -> None:
    while True:
        try:
            await run_once()
        except Exception:
            logger.exception("broker_sync_loop_failed")
        await asyncio.sleep(SYNC_EVERY_S)


# ------------------------------------------------------ free self reader


def _app_secret() -> str:
    from core.config.settings import get_settings

    raw = get_settings().secret_key.get_secret_value()
    return f"{raw}|qf-connect-reader-v1"


def encrypt_secret(password: str) -> str:
    from core.security.credential_encryption import encrypt_aes256_gcm

    return encrypt_aes256_gcm(password, secret_key=_app_secret())


def decrypt_secret(token_: str) -> str:
    from core.security.credential_encryption import decrypt_aes256_gcm

    return decrypt_aes256_gcm(token_, secret_key=_app_secret())


def _reader_fernet() -> Any:
    import base64
    import hashlib

    from cryptography.fernet import Fernet

    digest = hashlib.sha256(f"qf-reader-seal-v1|{reader_token()}".encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


READER_SEEN: dict[str, Any] = {"at": None, "jobs": 0, "reports": 0}


def reader_authorized(header_value: str | None) -> bool:
    import hmac

    tok = reader_token()
    return bool(tok) and len(tok) >= 24 and hmac.compare_digest(tok, header_value or "")


def _broker_password(account: dict[str, Any]) -> str:
    """From the broker vault, for this account and its owner only."""
    from uuid import UUID

    from app.application.services.worker_credential_vault import (
        load_vault_credential,
    )

    found = load_vault_credential(
        broker_account_id=UUID(str(account["provider_ref"])),
        user_id=UUID(str(account["user_id"])),
    )
    if found is None or found.login != str(account.get("login") or ""):
        raise LookupError("no credential")
    return found.password


def reader_jobs(
    limit: int = 20, *, now: datetime | None = None
) -> list[dict[str, Any]]:
    """Accounts the reader should read now, each with a sealed password."""
    import json

    from app.application.services import qf_connect as qc

    now = now or datetime.now(UTC)
    f = _reader_fernet()
    out: list[dict[str, Any]] = []
    for a in qc.reader_due(max(1, min(limit, 50)), now=now):
        try:
            secret = (
                _broker_password(a)
                if a.get("source") == "broker"
                else decrypt_secret(str(a["secret_enc"]))
            )
        except Exception:
            qc.set_sync_state(a["id"], "error", "Please connect this account again.")
            continue
        since_raw = a.get("history_synced_until")
        since = (
            (
                since_raw
                if isinstance(since_raw, datetime)
                else datetime.fromisoformat(str(since_raw))
            )
            - timedelta(days=2)
            if since_raw
            else now - timedelta(days=HISTORY_DAYS)
        )
        sealed = f.encrypt(
            json.dumps({"account_id": a["id"], "password": secret}).encode()
        ).decode()
        out.append(
            {
                "account_id": a["id"],
                "login": a.get("login"),
                "server": a.get("server"),
                "history_from": since.isoformat(),
                "sealed": sealed,
            }
        )
    return out


def unseal_for_reader(sealed: str, reader_tok: str) -> dict[str, Any]:
    """Used by the reader agent (and tests) to open a sealed job."""
    import base64
    import hashlib
    import json

    from cryptography.fernet import Fernet

    digest = hashlib.sha256(f"qf-reader-seal-v1|{reader_tok}".encode()).digest()
    data: dict[str, Any] = json.loads(
        Fernet(base64.urlsafe_b64encode(digest)).decrypt(
            sealed.encode(), ttl=SEAL_TTL_S
        )
    )
    return data


_MT5_DEAL_TYPE = {0: "DEAL_TYPE_BUY", 1: "DEAL_TYPE_SELL"}
_MT5_ENTRY = {
    0: "DEAL_ENTRY_IN",
    1: "DEAL_ENTRY_OUT",
    2: "DEAL_ENTRY_INOUT",
    3: "DEAL_ENTRY_OUT_BY",
}
_MT5_MODE = {0: "demo", 1: "contest", 2: "real"}


def _ts(v: Any) -> str:
    try:
        return datetime.fromtimestamp(float(v), tz=UTC).isoformat()
    except (TypeError, ValueError, OSError):
        return str(v)


def normalize_mt5_deal(d: dict[str, Any]) -> dict[str, Any]:
    """MetaTrader5 Python TradeDeal fields -> the provider-neutral shape."""
    t = d.get("time_msc")
    when = _ts(float(t) / 1000) if t else _ts(d.get("time"))
    return {
        "id": str(d.get("ticket")),
        "type": _MT5_DEAL_TYPE.get(int(d.get("type", -1)), f"OTHER_{d.get('type')}"),
        "entryType": _MT5_ENTRY.get(int(d.get("entry", -1)), ""),
        "positionId": str(d.get("position_id") or ""),
        "symbol": d.get("symbol"),
        "volume": d.get("volume"),
        "price": d.get("price"),
        "profit": d.get("profit"),
        "commission": _f(d.get("commission")) + _f(d.get("fee")),
        "swap": d.get("swap"),
        "time": when,
        "stopLoss": d.get("sl") if d.get("sl") is not None else None,
    }


def apply_slot_journal(
    broker_account_id: str, report: dict[str, Any]
) -> dict[str, Any]:
    """Trades read by the robot's own terminal for one connected account."""
    from app.application.services import qf_connect as qc

    acc = qc.linked_broker_account(broker_account_id)
    if acc is None:
        return {"ok": False, "error": "not_linked"}
    status = apply_reader_report({**report, "account_id": acc["id"], "ok": True})
    return {"ok": status == "ok", "status": status}


def apply_reader_report(report: dict[str, Any], *, now: datetime | None = None) -> str:
    """Store what the reader read for one account. Returns the sync status."""
    from app.application.services import qf_connect as qc

    now = now or datetime.now(UTC)
    acc = qc._raw_account(str(report.get("account_id") or ""))
    if acc is None or acc.get("provider_region") != "self":
        raise LookupError("unknown account")
    if not report.get("ok"):
        code = str(report.get("error") or "")
        if code == "auth":
            qc.set_sync_state(
                acc["id"],
                "auth_failed",
                (
                    "The broker refused this login. Connect it again on the "
                    "Broker page."
                    if acc.get("source") == "broker"
                    else "The broker rejected this login, password or server. Remove "
                    "the account and connect it again with the correct investor "
                    "password."
                ),
            )
            return "auth_failed"
        qc.set_sync_state(
            acc["id"],
            "broker_offline" if code == "offline" else "error",
            "The broker server did not answer. QuantForg will keep trying.",
        )
        return "error"
    info = report.get("account") or {}
    if acc.get("login") and str(info.get("login") or "") != str(acc["login"]):
        # Never file one account's trades under another.
        logger.warning("reader_report_wrong_account", account_id=acc["id"])
        qc.set_sync_state(acc["id"], "error", "Temporary error. Retrying.")
        return "error"
    positions = report.get("positions") or []
    deals = [
        normalize_mt5_deal(d)
        for d in (report.get("deals") or [])
        if isinstance(d, dict)
    ]
    trades = deals_to_trades(deals)
    user_id = str(acc["user_id"])
    for i in range(0, len(trades), qc.MAX_TRADES_PER_SYNC):
        qc.upsert_trades(user_id, acc["id"], trades[i : i + qc.MAX_TRADES_PER_SYNC])
    balance = _f(info.get("balance"))
    payload = {
        "account": {
            "login": info.get("login"),
            "server": info.get("server"),
            "company": info.get("company"),
            "currency": info.get("currency"),
            "trade_mode": _MT5_MODE.get(int(info.get("trade_mode", -1))),
            "balance": info.get("balance"),
            "equity": info.get("equity"),
            "margin": info.get("margin"),
            "profit": info.get("profit"),
            "day_start_balance": _day_start_balance(user_id, acc["id"], balance, now),
        },
        "positions": [
            {
                "ticket": p.get("ticket"),
                "symbol": p.get("symbol"),
                "side": "buy" if int(p.get("type", 0)) == 0 else "sell",
                "volume": p.get("volume"),
                "open_price": p.get("price_open"),
                "sl": p.get("sl"),
                "tp": p.get("tp"),
                "profit": p.get("profit"),
                "open_time": _ts(p.get("time")),
            }
            for p in positions
            if isinstance(p, dict)
        ],
    }
    qc.apply_sync(acc, payload, now=now)
    qc.set_sync_state(acc["id"], "ok", None, history_until=now)
    return "ok"
