"""3-day free robot trial on DEMO accounts.

Rules:
• One trial per customer, ever; it starts when the customer presses Start.
• It lets the robot trade only accounts that MT5 itself reports as demo or
  contest (``trade_mode``); a live account still needs a paid plan. Callers
  that do not know the account type never get the trial.
• Owner switch ``QF_DEMO_TRIAL`` in Admin (default on); turning it off stops
  new trials and existing ones at once.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

TRIAL_DAYS = 3

_CREATE = """
CREATE TABLE IF NOT EXISTS public.demo_trials (
    user_id TEXT PRIMARY KEY,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL
);
ALTER TABLE public.demo_trials ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.demo_trials ADD COLUMN IF NOT EXISTS ip_hash TEXT;
ALTER TABLE public.demo_trials ADD COLUMN IF NOT EXISTS account_key TEXT;
CREATE INDEX IF NOT EXISTS demo_trials_ip_hash ON public.demo_trials (ip_hash);
CREATE TABLE IF NOT EXISTS public.demo_trial_accounts (
    account_key TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    claimed_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.demo_trial_accounts ENABLE ROW LEVEL SECURITY
"""
# Trials started from one network in 30 days before new ones are refused.
# Two, not one: families and offices often share a public address.
MAX_TRIALS_PER_NETWORK = 2
_ACCOUNTS: dict[str, str] = {}
_MEM: dict[str, dict[str, Any]] = {}
_schema_ready = False


class TrialError(ValueError):
    pass


def _db() -> bool:
    global _schema_ready
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return False
    from app.infrastructure.persistence.direct_postgres import (
        direct_postgres_available,
        execute,
    )

    if not direct_postgres_available():
        return False
    if not _schema_ready:
        for stmt in _CREATE.strip().split(";"):
            if stmt.strip():
                execute(stmt)
        _schema_ready = True
    return True


def reset_for_tests() -> None:
    _MEM.clear()
    _ACCOUNTS.clear()


def ip_hash(ip: str | None) -> str | None:
    """Keyed hash of the client address: comparable, never stored in clear."""
    import hashlib

    raw = (ip or "").strip()
    if not raw:
        return None
    secret = os.environ.get("SECRET_KEY") or os.environ.get("JWT_SECRET") or "qf"
    return hashlib.sha256(f"{secret}|trial|{raw}".encode()).hexdigest()[:32]


def account_key(server: str | None, login: str | None) -> str | None:
    srv = (server or "").strip().lower()
    lg = (login or "").strip()
    return f"{srv}|{lg}" if srv and lg else None


def enabled() -> bool:
    try:
        from app.application.services.trend_settings_store import trend_setting

        raw = trend_setting("QF_DEMO_TRIAL")
    except Exception:
        raw = os.environ.get("QF_DEMO_TRIAL")
    return str(raw if raw is not None else "on").strip().lower() not in {
        "0",
        "false",
        "off",
        "no",
    }


def _row(user_id: str) -> dict[str, Any] | None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT started_at, expires_at FROM public.demo_trials WHERE user_id = $1",
            user_id,
        )
        return dict(rows[0]) if rows else None
    return _MEM.get(user_id)


def status(user_id: str, *, now: datetime | None = None) -> dict[str, Any]:
    now = now or datetime.now(UTC)
    row = _row(user_id)
    on = enabled()
    if row is None:
        return {
            "state": "available" if on else "off",
            "days": TRIAL_DAYS,
            "enabled": on,
        }
    exp = row["expires_at"]
    active = on and exp > now
    return {
        "state": "active" if active else "ended",
        "started_at": row["started_at"].isoformat(),
        "expires_at": exp.isoformat(),
        "days_left": (
            max(0, (exp - now).days + (1 if (exp - now).seconds else 0))
            if active
            else 0
        ),
        "hours_left": (
            max(0, int((exp - now).total_seconds() // 3600)) if active else 0
        ),
        "days": TRIAL_DAYS,
        "enabled": on,
    }


def start(
    user_id: str, *, now: datetime | None = None, ip: str | None = None
) -> dict[str, Any]:
    """One trial per customer, ever. Also refused when the email is not
    verified, or when this network already started too many trials lately."""
    if not enabled():
        raise TrialError("The free demo trial is not available right now.")
    now = now or datetime.now(UTC)
    if _row(user_id) is not None:
        raise TrialError("You have already used your free demo trial.")
    exp = now + timedelta(days=TRIAL_DAYS)
    iph = ip_hash(ip)
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        ok = fetch(
            "SELECT a.email_confirmed_at IS NOT NULL AS verified "
            "FROM public.users u JOIN auth.users a ON a.id = u.auth_user_id "
            "WHERE u.id::text = $1",
            user_id,
        )
        if ok and not ok[0]["verified"]:
            raise TrialError("Verify your email address first, then start the trial.")
        if iph:
            n = fetch(
                "SELECT count(*) AS n FROM public.demo_trials "
                "WHERE ip_hash = $1 "
                "AND started_at > $2::timestamptz - interval '30 days'",
                iph,
                now,
            )
            if n and int(n[0]["n"]) >= MAX_TRIALS_PER_NETWORK:
                raise TrialError(
                    "Free trials were already used from this network. "
                    "Choose a plan, or contact support if this is a mistake."
                )
        rows = fetch(
            "INSERT INTO public.demo_trials (user_id, started_at, expires_at, ip_hash) "
            "VALUES ($1, $2, $3, $4) ON CONFLICT DO NOTHING RETURNING user_id",
            user_id,
            now,
            exp,
            iph,
        )
        if not rows:
            raise TrialError("You have already used your free demo trial.")
    else:
        if iph and (
            sum(1 for r in _MEM.values() if r.get("ip_hash") == iph)
            >= MAX_TRIALS_PER_NETWORK
        ):
            raise TrialError(
                "Free trials were already used from this network. "
                "Choose a plan, or contact support if this is a mistake."
            )
        _MEM[user_id] = {"started_at": now, "expires_at": exp, "ip_hash": iph}
    logger.info("demo_trial_started", user_id=user_id)
    return status(user_id, now=now)


def demo_trial_active(user_id: str, *, now: datetime | None = None) -> bool:
    try:
        return bool(status(user_id, now=now)["state"] == "active")
    except Exception:
        logger.warning("demo_trial_read_failed")
        return False


def claim_account(user_id: str, server: str | None, login: str | None) -> bool:
    """Bind a demo MT5 account to the first customer who trades it on a trial.

    The same demo account can never carry a second free trial under another
    QuantForg account. Returns True when the account is (now) this customer's.
    """
    key = account_key(server, login)
    if not key:
        return False
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute, fetch

        fetch(
            "INSERT INTO public.demo_trial_accounts (account_key, user_id) "
            "VALUES ($1, $2) ON CONFLICT (account_key) DO NOTHING RETURNING user_id",
            key,
            user_id,
        )
        rows = fetch(
            "SELECT user_id FROM public.demo_trial_accounts WHERE account_key = $1",
            key,
        )
        mine = bool(rows) and str(rows[0]["user_id"]) == user_id
        if mine:
            execute(
                "UPDATE public.demo_trials SET account_key = COALESCE(account_key, $2) "
                "WHERE user_id = $1",
                user_id,
                key,
            )
        return mine
    owner = _ACCOUNTS.setdefault(key, user_id)
    return owner == user_id


def trial_account_ok(user_id: str, broker_account_id: str) -> bool:
    """For a trial user: is this broker account bound to them (binding it if free)?"""
    if not _db():
        return True
    from app.infrastructure.persistence.direct_postgres import fetch

    rows = fetch(
        "SELECT server, external_account_id FROM public.broker_accounts "
        "WHERE id = $1::uuid AND user_id::text = $2",
        broker_account_id,
        user_id,
    )
    if not rows:
        return False
    return claim_account(user_id, rows[0]["server"], rows[0]["external_account_id"])


def admin_list(limit: int = 200) -> list[dict[str, Any]]:
    """Owner view: every trial with its customer, dates and bound demo account."""
    if not _db():
        return [
            {
                "user_id": uid,
                "email": "",
                "started_at": r["started_at"].isoformat(),
                "expires_at": r["expires_at"].isoformat(),
                "account": "",
                "paid": False,
            }
            for uid, r in _MEM.items()
        ]
    from app.infrastructure.persistence.direct_postgres import fetch

    rows = fetch(
        """
        SELECT t.user_id, u.email, t.started_at, t.expires_at, t.account_key,
               EXISTS (SELECT 1 FROM public.licenses l
                        WHERE l.user_id::text = t.user_id
                          AND lower(l.status) = 'active'
                          AND (l.expires_at IS NULL OR l.expires_at > now())) AS paid
          FROM public.demo_trials t
          LEFT JOIN public.users u ON u.id::text = t.user_id
         ORDER BY t.started_at DESC
         LIMIT $1
        """,
        max(1, min(int(limit), 1000)),
    )
    out = []
    for r in rows:
        key = str(r.get("account_key") or "")
        srv, _, login = key.partition("|")
        out.append(
            {
                "user_id": str(r["user_id"]),
                "email": str(r.get("email") or ""),
                "started_at": r["started_at"].isoformat(),
                "expires_at": r["expires_at"].isoformat(),
                "account": f"{srv} ***{login[-4:]}" if login else "",
                "paid": bool(r.get("paid")),
            }
        )
    return out
