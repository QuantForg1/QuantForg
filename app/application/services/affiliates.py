"""Affiliate program: cash commission on payments by referred customers.

• Any customer can join with a payout address; their referral link stays the
  same as the free-month referral link.
• On every confirmed payment by a customer they referred, the affiliate earns
  ``QF_AFFILIATE_RATE_PCT`` percent (Admin, default 20%) of the amount.
• A commission becomes available after 14 days (refund window), then the
  affiliate can request a payout (minimum $50). The owner pays it manually
  and marks it paid in Admin. QuantForg never sends money automatically.
"""

from __future__ import annotations

import os
import re
from datetime import UTC, datetime, timedelta
from decimal import ROUND_DOWN, Decimal
from typing import Any
from uuid import uuid4

from core.logging import get_logger

logger = get_logger(__name__)

HOLD_DAYS = 14
MIN_PAYOUT_USD = Decimal("50")
DEFAULT_RATE = Decimal("20")
METHODS = {
    "usdt_trc20": "USDT (TRC20)",
    "usdt_bep20": "USDT (BEP20)",
    "payoneer": "Payoneer email",
}

_MEM: dict[str, dict[str, Any]] = {"accounts": {}, "commissions": {}, "payouts": {}}


class AffiliateError(ValueError):
    pass


def _db() -> bool:
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return False
    from app.infrastructure.persistence.direct_postgres import direct_postgres_available

    return bool(direct_postgres_available())


def reset_for_tests() -> None:
    for v in _MEM.values():
        v.clear()


def rate_pct() -> Decimal:
    try:
        from app.application.services.trend_settings_store import trend_setting

        raw = trend_setting("QF_AFFILIATE_RATE_PCT")
    except Exception:
        raw = os.environ.get("QF_AFFILIATE_RATE_PCT")
    try:
        value = Decimal(str(raw)) if raw not in (None, "") else DEFAULT_RATE
    except Exception:
        value = DEFAULT_RATE
    return max(Decimal("0"), min(Decimal("50"), value))


def personal_rate(acc: dict[str, Any] | None) -> Decimal:
    custom = acc.get("custom_rate_pct") if acc else None
    if custom is not None:
        return max(Decimal("0"), min(Decimal("60"), Decimal(str(custom))))
    return rate_pct()


def students(user_id: str) -> dict[str, int]:
    """People who signed up with this affiliate's link, and how many paid."""
    if _db():
        signed = _fetch(
            "SELECT count(*) AS n FROM referral_attributions "
            "WHERE referrer_user_id::text = $1",
            user_id,
        )[0]["n"]
        paying = _fetch(
            "SELECT count(DISTINCT customer_user_id) AS n FROM "
            "public.affiliate_commissions WHERE affiliate_user_id = $1 "
            "AND status <> 'void'",
            user_id,
        )[0]["n"]
        return {"signed_up": int(signed), "paying": int(paying)}
    paying = {
        c.get("customer_user_id", c["id"])
        for c in _MEM["commissions"].values()
        if c["affiliate_user_id"] == user_id and c["status"] != "void"
    }
    return {"signed_up": len(paying), "paying": len(paying)}


def commission_for(amount_usd: Decimal, rate: Decimal) -> Decimal:
    return (amount_usd * rate / Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_DOWN
    )


def clean_destination(method: str, raw: str) -> str:
    value = (raw or "").strip()
    if method in ("usdt_trc20",):
        if not re.fullmatch(r"T[1-9A-HJ-NP-Za-km-z]{33}", value):
            raise AffiliateError(
                "Enter a valid USDT TRC20 address (starts with T, 34 characters)."
            )
    elif method == "usdt_bep20":
        if not re.fullmatch(r"0x[0-9a-fA-F]{40}", value):
            raise AffiliateError(
                "Enter a valid BEP20 address (0x followed by 40 characters)."
            )
    elif method == "payoneer":
        if not re.fullmatch(r"[^@\s]{1,64}@[^@\s]{1,190}\.[A-Za-z]{2,}", value):
            raise AffiliateError("Enter the email address of your Payoneer account.")
    else:
        raise AffiliateError("Choose a payout method.")
    return value


# --------------------------------------------- payment hook (billing session)


async def record_affiliate_commission(
    session: Any, *, user_id: str, order_id: str, amount_usd: Any, now: datetime
) -> str:
    """Called from the payment confirmation; best effort, never raises."""
    from sqlalchemy import text

    try:
        rate = rate_pct()
        amount = Decimal(str(amount_usd or "0"))
        if amount <= 0:
            return "off"
        async with session.begin_nested():
            ref = (
                (
                    await session.execute(
                        text(
                            "SELECT a.referrer_user_id, f.custom_rate_pct "
                            "FROM referral_attributions a "
                            "JOIN affiliate_accounts f "
                            "ON f.user_id = a.referrer_user_id::text "
                            "WHERE a.referred_user_id = :uid AND f.status = 'active' "
                            "AND (a.created_at IS NULL OR a.created_at <= :now)"
                        ),
                        {"uid": user_id, "now": now},
                    )
                )
                .mappings()
                .first()
            )
            if ref is None:
                return "no_affiliate"
            affiliate = str(ref["referrer_user_id"])
            if affiliate == user_id:
                return "self_referral"
            custom = ref.get("custom_rate_pct") if hasattr(ref, "get") else None
            if custom is not None:
                rate = max(Decimal("0"), min(Decimal("60"), Decimal(str(custom))))
            if rate <= 0:
                return "off"
            commission = commission_for(amount, rate)
            if commission <= 0:
                return "zero"
            res = await session.execute(
                text(
                    "INSERT INTO affiliate_commissions (id, order_id, "
                    "affiliate_user_id, customer_user_id, amount_usd, rate_pct, "
                    "commission_usd, available_at) VALUES (:id, :order_id, :aff, "
                    ":cust, :amount, :rate, :commission, :avail) "
                    "ON CONFLICT (order_id) DO NOTHING"
                ),
                {
                    "id": uuid4().hex,
                    "order_id": order_id,
                    "aff": affiliate,
                    "cust": user_id,
                    "amount": amount,
                    "rate": rate,
                    "commission": commission,
                    "avail": now + timedelta(days=HOLD_DAYS),
                },
            )
            if getattr(res, "rowcount", 1) == 0:
                return "already_recorded"
        logger.info(
            "affiliate_commission", order_id=order_id, commission=str(commission)
        )
        return "recorded"
    except Exception as exc:
        logger.warning(
            "affiliate_commission_skipped", order_id=order_id, error=type(exc).__name__
        )
        return "error"


# ----------------------------------------------------------- customer side


def _fetch(sql: str, *args: Any) -> list[dict[str, Any]]:
    from app.infrastructure.persistence.direct_postgres import fetch

    return fetch(sql, *args)


def _exec(sql: str, *args: Any) -> None:
    from app.infrastructure.persistence.direct_postgres import execute

    execute(sql, *args)


def get_account(user_id: str) -> dict[str, Any] | None:
    if _db():
        rows = _fetch(
            "SELECT * FROM public.affiliate_accounts WHERE user_id = $1", user_id
        )
        return dict(rows[0]) if rows else None
    return _MEM["accounts"].get(user_id)


def join(user_id: str, method: str, destination: str) -> dict[str, Any]:
    dest = clean_destination(method, destination)
    now = datetime.now(UTC)
    if _db():
        _exec(
            "INSERT INTO public.affiliate_accounts "
            "(user_id, payout_method, payout_destination) "
            "VALUES ($1, $2, $3) ON CONFLICT (user_id) DO UPDATE SET "
            "payout_method = EXCLUDED.payout_method, "
            "payout_destination = EXCLUDED.payout_destination, updated_at = NOW()",
            user_id,
            method,
            dest,
        )
    else:
        prev = _MEM["accounts"].get(user_id) or {"status": "active", "created_at": now}
        _MEM["accounts"][user_id] = {
            **prev,
            "user_id": user_id,
            "payout_method": method,
            "payout_destination": dest,
        }
    return dashboard(user_id)


def _commissions(user_id: str) -> list[dict[str, Any]]:
    if _db():
        return _fetch(
            "SELECT * FROM public.affiliate_commissions WHERE affiliate_user_id = $1 "
            "ORDER BY created_at DESC LIMIT 500",
            user_id,
        )
    return sorted(
        (c for c in _MEM["commissions"].values() if c["affiliate_user_id"] == user_id),
        key=lambda c: c["created_at"],
        reverse=True,
    )


def _payouts(user_id: str | None = None) -> list[dict[str, Any]]:
    if _db():
        if user_id:
            return _fetch(
                "SELECT * FROM public.affiliate_payouts WHERE user_id = $1 "
                "ORDER BY requested_at DESC LIMIT 200",
                user_id,
            )
        return _fetch(
            "SELECT * FROM public.affiliate_payouts "
            "ORDER BY requested_at DESC LIMIT 500"
        )
    return sorted(
        (p for p in _MEM["payouts"].values() if not user_id or p["user_id"] == user_id),
        key=lambda p: p["requested_at"],
        reverse=True,
    )


def balances(user_id: str, *, now: datetime | None = None) -> dict[str, Decimal]:
    now = now or datetime.now(UTC)
    earned = held = Decimal("0")
    paid = Decimal("0")
    for c in _commissions(user_id):
        amt = Decimal(str(c["commission_usd"]))
        if c["status"] == "void":
            continue
        if c["status"] == "paid":
            paid += amt
        elif c["available_at"] > now:
            held += amt
        else:
            earned += amt
    requested = sum(
        (
            Decimal(str(p["amount_usd"]))
            for p in _payouts(user_id)
            if p["status"] == "requested"
        ),
        Decimal("0"),
    )
    paid_out = sum(
        (
            Decimal(str(p["amount_usd"]))
            for p in _payouts(user_id)
            if p["status"] == "paid"
        ),
        Decimal("0"),
    )
    available = max(Decimal("0"), earned + paid - paid_out - requested)
    return {
        "pending": held,
        "available": available,
        "requested": requested,
        "paid": paid_out,
        "lifetime": earned + held + paid,
    }


def dashboard(user_id: str) -> dict[str, Any]:
    acc = get_account(user_id)
    b = balances(user_id)

    def iso(v: Any) -> Any:
        return v.isoformat() if hasattr(v, "isoformat") else v

    return {
        "joined": acc is not None,
        "status": acc["status"] if acc else None,
        "payout_method": acc["payout_method"] if acc else None,
        "payout_destination": acc["payout_destination"] if acc else None,
        "methods": METHODS,
        "rate_pct": float(personal_rate(acc)),
        "tier": (acc.get("tier") if acc else None) or "affiliate",
        "students": students(user_id) if acc else {"signed_up": 0, "paying": 0},
        "hold_days": HOLD_DAYS,
        "min_payout_usd": float(MIN_PAYOUT_USD),
        "balances": {k: float(v) for k, v in b.items()},
        "commissions": [
            {
                "id": c["id"],
                "amount_usd": float(c["amount_usd"]),
                "rate_pct": float(c["rate_pct"]),
                "commission_usd": float(c["commission_usd"]),
                "status": c["status"],
                "available_at": iso(c["available_at"]),
                "created_at": iso(c["created_at"]),
            }
            for c in _commissions(user_id)[:100]
        ],
        "payouts": [
            {
                "id": p["id"],
                "amount_usd": float(p["amount_usd"]),
                "status": p["status"],
                "payout_method": p["payout_method"],
                "requested_at": iso(p["requested_at"]),
                "processed_at": iso(p.get("processed_at")),
                "note": p.get("note"),
            }
            for p in _payouts(user_id)[:50]
        ],
    }


def request_payout(user_id: str, *, now: datetime | None = None) -> dict[str, Any]:
    acc = get_account(user_id)
    if acc is None or acc["status"] != "active":
        raise AffiliateError("Join the affiliate program first.")
    amount = balances(user_id, now=now)["available"]
    if amount < MIN_PAYOUT_USD:
        raise AffiliateError(f"The minimum payout is ${MIN_PAYOUT_USD:.0f}.")
    row = {
        "id": uuid4().hex,
        "user_id": user_id,
        "amount_usd": amount,
        "payout_method": acc["payout_method"],
        "payout_destination": acc["payout_destination"],
        "status": "requested",
        "requested_at": now or datetime.now(UTC),
        "processed_at": None,
        "note": None,
    }
    if _db():
        _exec(
            "INSERT INTO public.affiliate_payouts (id, user_id, amount_usd, "
            "payout_method, "
            "payout_destination) VALUES ($1, $2, $3, $4, $5)",
            row["id"],
            user_id,
            amount,
            row["payout_method"],
            row["payout_destination"],
        )
    else:
        _MEM["payouts"][row["id"]] = row
    logger.info("affiliate_payout_requested", user_id=user_id, amount=str(amount))
    return dashboard(user_id)


# --------------------------------------------------------------- owner side


def admin_overview() -> dict[str, Any]:
    payouts = _payouts()
    emails: dict[str, str] = {}
    ids = sorted({str(p["user_id"]) for p in payouts})
    if ids and _db():
        rows = _fetch(
            "SELECT id::text AS id, email FROM public.users "
            "WHERE id::text = ANY($1::text[])",
            ids,
        )
        emails = {str(r["id"]): str(r["email"]) for r in rows}
    affiliates = (
        _fetch("SELECT count(*) AS n FROM public.affiliate_accounts")[0]["n"]
        if _db()
        else len(_MEM["accounts"])
    )
    accounts = (
        _fetch(
            "SELECT a.user_id, a.status, a.tier, a.custom_rate_pct, a.created_at, "
            "u.email FROM public.affiliate_accounts a LEFT JOIN public.users u "
            "ON u.id::text = a.user_id ORDER BY a.created_at DESC LIMIT 300"
        )
        if _db()
        else [dict(v, email=None) for v in _MEM["accounts"].values()]
    )
    return {
        "affiliates": int(affiliates),
        "accounts": [
            {
                "user_id": a["user_id"],
                "email": a.get("email"),
                "status": a.get("status") or "active",
                "tier": a.get("tier") or "affiliate",
                "custom_rate_pct": (
                    float(a["custom_rate_pct"])
                    if a.get("custom_rate_pct") is not None
                    else None
                ),
                "students": students(str(a["user_id"])),
            }
            for a in accounts
        ],
        "rate_pct": float(rate_pct()),
        "payouts": [
            {
                "id": p["id"],
                "user_id": p["user_id"],
                "email": emails.get(str(p["user_id"])),
                "amount_usd": float(p["amount_usd"]),
                "payout_method": p["payout_method"],
                "payout_destination": p["payout_destination"],
                "status": p["status"],
                "requested_at": (
                    p["requested_at"].isoformat()
                    if hasattr(p["requested_at"], "isoformat")
                    else p["requested_at"]
                ),
                "note": p.get("note"),
            }
            for p in payouts
        ],
    }


def admin_set_payout(payout_id: str, status: str, note: str | None = None) -> None:
    if status not in ("paid", "rejected"):
        raise AffiliateError("Status must be paid or rejected.")
    clean_note = (note or "").strip()[:300] or None
    now = datetime.now(UTC)
    if _db():
        rows = _fetch(
            "UPDATE public.affiliate_payouts "
            "SET status = $1, note = $2, processed_at = $3 "
            "WHERE id = $4 AND status = 'requested' RETURNING id",
            status,
            clean_note,
            now,
            payout_id,
        )
        if not rows:
            raise AffiliateError("Payout not found or already processed.")
        return
    p = _MEM["payouts"].get(payout_id)
    if p is None or p["status"] != "requested":
        raise AffiliateError("Payout not found or already processed.")
    p.update(status=status, note=clean_note, processed_at=now)


def admin_set_account(
    user_id: str, *, tier: str, custom_rate_pct: float | None, status: str = "active"
) -> None:
    if tier not in ("affiliate", "educator"):
        raise AffiliateError("Tier must be affiliate or educator.")
    if status not in ("active", "suspended"):
        raise AffiliateError("Status must be active or suspended.")
    rate = None
    if custom_rate_pct is not None:
        rate = Decimal(str(custom_rate_pct))
        if not Decimal("0") <= rate <= Decimal("60"):
            raise AffiliateError("Rate must be between 0 and 60.")
    if _db():
        rows = _fetch(
            "UPDATE public.affiliate_accounts SET tier = $1, custom_rate_pct = $2, "
            "status = $3, updated_at = NOW() WHERE user_id = $4 RETURNING user_id",
            tier,
            rate,
            status,
            user_id,
        )
        if not rows:
            raise AffiliateError("Affiliate not found.")
        return
    acc = _MEM["accounts"].get(user_id)
    if acc is None:
        raise AffiliateError("Affiliate not found.")
    acc.update(tier=tier, custom_rate_pct=rate, status=status)
