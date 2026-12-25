"""QuantForg MT5 reader: logs into customers' MT5 accounts with their
investor (read-only) password and reports account state, open positions
and the deal history to QuantForg. It never places, changes or closes orders.

Runs on one Windows machine with a free MetaTrader 5 terminal. Settings
(environment variables):

    QF_API_BASE      e.g. https://quantforg-production-a5773849.up.railway.app/api/v1
    QF_READER_TOKEN  the same value as the Railway variable QF_READER_TOKEN
    MT5_TERMINAL     path to terminal64.exe (a portable install is best)

Start:  python -m services.mt5_reader_agent.reader
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
import sys
import time
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from cryptography.fernet import Fernet

log = logging.getLogger("qf-reader")

AUTH_CODES = {-6}  # MT5 "Authorization failed"
SEAL_TTL_S = 300


def _env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        sys.exit(f"Missing setting {name}")
    return value


def unseal(sealed: str, token: str) -> dict[str, Any]:
    digest = hashlib.sha256(f"qf-reader-seal-v1|{token}".encode()).digest()
    data: dict[str, Any] = json.loads(
        Fernet(base64.urlsafe_b64encode(digest)).decrypt(
            sealed.encode(), ttl=SEAL_TTL_S
        )
    )
    return data


def _rows(items: Any) -> list[dict[str, Any]]:
    return [x._asdict() for x in (items or ())]


def read_account(mt5: Any, job: dict[str, Any], password: str) -> dict[str, Any]:
    """Log in with the investor password and read everything. No trading calls."""
    ok = mt5.login(
        int(job["login"]), password=password, server=str(job["server"]), timeout=60_000
    )
    if not ok:
        code, _msg = mt5.last_error()
        return {
            "account_id": job["account_id"],
            "ok": False,
            "error": "auth" if code in AUTH_CODES else "offline",
        }
    info = mt5.account_info()
    if info is None:
        return {"account_id": job["account_id"], "ok": False, "error": "offline"}
    start = datetime.fromisoformat(job["history_from"]).astimezone(UTC)
    end = datetime.now(UTC) + timedelta(days=1)
    return {
        "account_id": job["account_id"],
        "ok": True,
        "account": info._asdict(),
        "positions": _rows(mt5.positions_get()),
        "deals": _rows(mt5.history_deals_get(start, end)),
    }


def run() -> None:
    import MetaTrader5 as mt5  # Windows only

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    base = _env("QF_API_BASE").rstrip("/")
    token = _env("QF_READER_TOKEN")
    terminal = _env("MT5_TERMINAL")
    if not mt5.initialize(path=terminal, portable=True):
        sys.exit(f"MT5 did not start: {mt5.last_error()}")
    headers = {"X-QF-Reader": token}
    with httpx.Client(timeout=60.0, headers=headers) as http:
        while True:
            try:
                r = http.get(f"{base}/connect/reader/jobs", params={"limit": 20})
                r.raise_for_status()
                body = r.json()
                jobs = body.get("jobs", [])
                for job in jobs:
                    try:
                        secret = unseal(job["sealed"], token)["password"]
                        report = read_account(mt5, job, secret)
                    except Exception as exc:  # one bad account never stops the loop
                        log.warning(
                            "read failed for %s: %s",
                            job.get("account_id"),
                            type(exc).__name__,
                        )
                        report = {
                            "account_id": job.get("account_id"),
                            "ok": False,
                            "error": "offline",
                        }
                    finally:
                        secret = ""
                    http.post(
                        f"{base}/connect/reader/report",
                        content=json.dumps(report, default=str),
                    )
                log.info("read %d account(s)", len(jobs))
                time.sleep(5 if jobs else float(body.get("interval_s", 60)) / 4)
            except Exception as exc:
                log.warning("cycle failed: %s", type(exc).__name__)
                time.sleep(15)


if __name__ == "__main__":
    run()
