"""Activation: a customer's goal, their first steps, and the owner's funnel.

Every step is read from data the platform already stores (lessons completed,
accounts connected, Telegram linked, ...). Nothing here is self-reported or
guessed, and nothing here can start the robot or send an order: the steps
only link to pages where the customer acts.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime
from itertools import pairwise
from typing import Any

from core.logging import get_logger

logger = get_logger(__name__)

GOALS: dict[str, str] = {
    "learn": "Learn to trade gold",
    "signals": "Follow gold trade ideas",
    "robot": "Run the gold robot",
    "prop": "Pass a prop firm challenge",
}

STEPS: dict[str, dict[str, str]] = {
    "lesson": {
        "title": "Finish your first Academy lesson",
        "detail": "Free, about 10 minutes. Start with gold basics.",
        "href": "/academy",
    },
    "telegram": {
        "title": "Link Telegram",
        "detail": "Get market alerts and robot updates on your phone.",
        "href": "/notifications",
    },
    "broker": {
        "title": "Connect an MT5 account",
        "detail": (
            "A demo account is the best first step. Your funds stay at your broker."
        ),
        "href": "/broker",
    },
    "trial": {
        "title": "Start the free 3-day demo trial",
        "detail": "The robot trades your demo account so you can watch it work.",
        "href": "/robot-control-center",
    },
    "journal": {
        "title": "Log your first trade in the journal",
        "detail": "Review entries, exits and mistakes in one place.",
        "href": "/my-journal",
    },
    "invite": {
        "title": "Invite a friend",
        "detail": "You both get a free month when they subscribe.",
        "href": "/invite",
    },
    "plan": {
        "title": "Choose a plan",
        "detail": "Needed only for live accounts and real-time signals.",
        "href": "/pricing",
    },
    "prop_tool": {
        "title": "Check your challenge rules",
        "detail": "Daily loss and drawdown limits, worked out for your account size.",
        "href": "/tools/prop-firm",
    },
}

PLAN_FOR_GOAL: dict[str, list[str]] = {
    "learn": ["lesson", "journal", "telegram", "invite"],
    "signals": ["telegram", "lesson", "broker", "plan"],
    "robot": ["broker", "trial", "lesson", "plan"],
    "prop": ["prop_tool", "lesson", "broker", "journal"],
}

_CREATE = """
CREATE TABLE IF NOT EXISTS public.user_onboarding (
    user_id TEXT PRIMARY KEY,
    goal TEXT NOT NULL,
    prop_tool_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.user_onboarding ENABLE ROW LEVEL SECURITY
"""
_MEM: dict[str, dict[str, Any]] = {}
_schema_ready = False


class ActivationError(ValueError):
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


# Each flag is a boolean column; the user id is passed as text and compared
# as text so tables with uuid or text user ids both work.
_FLAGS_SQL = """
SELECT
  EXISTS (SELECT 1 FROM public.course_progress WHERE user_id::text = $1) AS lesson,
  EXISTS (SELECT 1 FROM public.customer_telegram_links WHERE user_id::text = $1)
    AS telegram,
  (EXISTS (SELECT 1 FROM public.connect_accounts WHERE user_id::text = $1)
   OR EXISTS (SELECT 1 FROM public.broker_accounts WHERE user_id::text = $1)
   OR EXISTS (SELECT 1 FROM public.copy_followers
               WHERE user_id::text = $1 AND last_seen_at IS NOT NULL)) AS broker,
  EXISTS (SELECT 1 FROM public.demo_trials WHERE user_id::text = $1) AS trial,
  EXISTS (SELECT 1 FROM public.journal_trades WHERE user_id::text = $1) AS journal,
  EXISTS (SELECT 1 FROM public.referral_attributions
           WHERE referrer_user_id::text = $1) AS invite,
  EXISTS (SELECT 1 FROM public.licenses
           WHERE user_id::text = $1 AND lower(status) = 'active'
             AND (expires_at IS NULL OR expires_at > now())) AS plan
"""


def _flags(user_id: str) -> dict[str, bool]:
    if not _db():
        return dict(_MEM.get(user_id, {}).get("flags", {}))
    from app.infrastructure.persistence.direct_postgres import fetch

    out: dict[str, bool] = {}
    try:
        rows = fetch(_FLAGS_SQL, user_id)
        if rows:
            out = {k: bool(v) for k, v in dict(rows[0]).items()}
    except Exception:
        # One missing table must not hide the whole checklist.
        logger.warning("activation_flags_read_failed")
    return out


def _row(user_id: str) -> dict[str, Any] | None:
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(
            "SELECT goal, prop_tool_at FROM public.user_onboarding WHERE user_id = $1",
            user_id,
        )
        return dict(rows[0]) if rows else None
    row = _MEM.get(user_id)
    return (
        {"goal": row.get("goal"), "prop_tool_at": row.get("prop_tool_at")}
        if row and row.get("goal")
        else None
    )


def _welcome_due(user_id: str) -> bool:
    """True until the card was shown once. Unsure means no: never nag."""
    if not _db():
        return not _MEM.get(user_id, {}).get("welcomed", False)
    from app.infrastructure.persistence.direct_postgres import fetch

    try:
        return not fetch(
            "SELECT 1 FROM public.user_welcome_seen WHERE user_id = $1", user_id
        )
    except Exception:
        logger.warning("welcome_seen_read_failed")
        return False


def mark_welcomed(user_id: str) -> None:
    """The first-visit card was on this person's screen."""
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.user_welcome_seen (user_id) VALUES ($1) "
            "ON CONFLICT (user_id) DO NOTHING",
            user_id,
        )
    else:
        _MEM.setdefault(user_id, {})["welcomed"] = True


def status(user_id: str) -> dict[str, Any]:
    row = _row(user_id)
    goal = str(row["goal"]) if row else None
    flags = _flags(user_id)
    if row and row.get("prop_tool_at"):
        flags["prop_tool"] = True
    keys = PLAN_FOR_GOAL.get(goal or "", [])
    steps = [{"key": k, **STEPS[k], "done": bool(flags.get(k))} for k in keys]
    done = sum(1 for s in steps if s["done"])
    nxt = next((s for s in steps if not s["done"]), None)
    return {
        "goal": goal,
        "goals": [{"key": k, "label": v} for k, v in GOALS.items()],
        "steps": steps,
        "done": done,
        "total": len(steps),
        "complete": bool(steps) and done == len(steps),
        "next": nxt,
        "welcome": _welcome_due(user_id),
    }


def set_goal(user_id: str, goal: str) -> dict[str, Any]:
    if goal not in GOALS:
        raise ActivationError("Unknown goal.")
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.user_onboarding (user_id, goal) VALUES ($1, $2) "
            "ON CONFLICT (user_id) DO UPDATE "
            "SET goal = EXCLUDED.goal, updated_at = NOW()",
            user_id,
            goal,
        )
    else:
        _MEM.setdefault(user_id, {})["goal"] = goal
    logger.info("activation_goal_set", goal=goal)
    return status(user_id)


def mark_prop_tool(user_id: str) -> None:
    """The prop challenge checker was used while signed in."""
    now = datetime.now(UTC)
    if _db():
        from app.infrastructure.persistence.direct_postgres import execute

        execute(
            "INSERT INTO public.user_onboarding (user_id, goal, prop_tool_at) "
            "VALUES ($1, 'prop', $2) ON CONFLICT (user_id) DO UPDATE "
            "SET prop_tool_at = COALESCE(public.user_onboarding.prop_tool_at, $2)",
            user_id,
            now,
        )
    else:
        _MEM.setdefault(user_id, {}).setdefault("goal", "prop")
        _MEM[user_id]["prop_tool_at"] = now


def set_flags_for_tests(user_id: str, **flags: bool) -> None:
    _MEM.setdefault(user_id, {}).setdefault("flags", {}).update(flags)


# ------------------------------------------------------------------ funnel

# Counted from auth.users, so people who never confirmed their email (and have
# no profile row yet) are part of the picture too.
_PEOPLE_CTE = """
WITH u AS (
  SELECT a.id AS auth_id, p.id::text AS id, a.email, a.created_at,
         a.email_confirmed_at, a.last_sign_in_at,
         COALESCE(p.display_name, '') AS name
    FROM auth.users a
    LEFT JOIN public.users p ON p.auth_user_id = a.id
   WHERE lower(coalesce(p.role::text, 'user')) NOT IN ('owner', 'admin')
     AND a.created_at >= now() - ($1::int || ' days')::interval
), f AS (
  SELECT u.*,
    u.email_confirmed_at IS NOT NULL AS verified,
    EXISTS (SELECT 1 FROM public.user_onboarding o WHERE o.user_id = u.id)
      AS goal_set,
    (EXISTS (SELECT 1 FROM public.connect_accounts c WHERE c.user_id::text = u.id)
     OR EXISTS (SELECT 1 FROM public.broker_accounts b WHERE b.user_id::text = u.id)
     OR EXISTS (SELECT 1 FROM public.copy_followers w
                 WHERE w.user_id::text = u.id AND w.last_seen_at IS NOT NULL))
      AS broker,
    EXISTS (SELECT 1 FROM public.demo_trials d WHERE d.user_id::text = u.id)
      AS trial,
    EXISTS (SELECT 1 FROM public.billing_orders k WHERE k.user_id::text = u.id)
      AS checkout,
    EXISTS (SELECT 1 FROM public.licenses l WHERE l.user_id::text = u.id
              AND lower(l.status) = 'active'
              AND (l.expires_at IS NULL OR l.expires_at > now())) AS paid,
    EXISTS (SELECT 1 FROM public.course_progress g WHERE g.user_id::text = u.id)
      AS lesson,
    EXISTS (SELECT 1 FROM public.customer_telegram_links t
             WHERE t.user_id::text = u.id) AS telegram
  FROM u
)
"""

_FUNNEL_SQL = _PEOPLE_CTE + """
SELECT count(*) AS signups,
       count(*) FILTER (WHERE verified) AS verified,
       count(*) FILTER (WHERE goal_set) AS goal_set,
       count(*) FILTER (WHERE broker) AS broker,
       count(*) FILTER (WHERE trial) AS trial,
       count(*) FILTER (WHERE checkout) AS checkout,
       count(*) FILTER (WHERE paid) AS paid,
       count(*) FILTER (WHERE lesson) AS lesson,
       count(*) FILTER (WHERE telegram) AS telegram
  FROM f
"""

_WAITING_SQL = _PEOPLE_CTE + """
SELECT email, name, created_at, last_sign_in_at, verified, goal_set, broker,
       trial, checkout, paid
  FROM f
 WHERE NOT paid
 ORDER BY created_at DESC
 LIMIT 200
"""

# The road from sign-up to a paying customer, in order.
FUNNEL_STAGES = [
    ("signups", "Signed up"),
    ("verified", "Confirmed email"),
    ("goal_set", "Picked a goal"),
    ("broker", "Connected MT5"),
    ("trial", "Started demo trial"),
    ("checkout", "Opened checkout"),
    ("paid", "Paying"),
]
# Useful, but not steps on that road.
FUNNEL_EXTRAS = [
    ("lesson", "Finished a lesson"),
    ("telegram", "Linked Telegram"),
]
# Steps everyone must pass. Goal and checkout are optional, so they are not
# used to name the biggest drop.
_REQUIRED = ("signups", "verified", "broker", "trial", "paid")


def stopped_at(row: dict[str, Any]) -> str:
    """The first required step this person has not done yet."""
    if not row.get("verified"):
        return "verified"
    if row.get("checkout") and not row.get("paid"):
        return "paid"
    for key in ("broker", "trial"):
        if not row.get(key):
            return key
    return "paid"


def biggest_drop(counts: dict[str, int]) -> dict[str, Any] | None:
    labels = dict(FUNNEL_STAGES)
    worst: dict[str, Any] | None = None
    for before, after in pairwise(_REQUIRED):
        a, b = counts.get(before, 0), counts.get(after, 0)
        lost = a - b
        if a <= 0 or lost <= 0:
            continue
        if worst is None or lost > worst["lost"]:
            worst = {
                "from": labels[before],
                "to": labels[after],
                "lost": lost,
                "pct": round(100.0 * lost / a, 1),
            }
    return worst


def funnel(days: int = 30) -> dict[str, Any]:
    days = max(1, min(int(days), 3650))
    counts: dict[str, int] = {}
    goals: dict[str, int] = {}
    waiting: list[dict[str, Any]] = []
    if _db():
        from app.infrastructure.persistence.direct_postgres import fetch

        rows = fetch(_FUNNEL_SQL, days)
        counts = {k: int(v or 0) for k, v in dict(rows[0]).items()} if rows else {}
        for r in fetch(
            "SELECT o.goal, count(*) AS n FROM public.user_onboarding o "
            "JOIN public.users u ON u.id::text = o.user_id "
            "WHERE u.created_at >= now() - ($1::int || ' days')::interval "
            "GROUP BY o.goal",
            days,
        ):
            goals[str(r["goal"])] = int(r["n"])
        for r in fetch(_WAITING_SQL, days):
            row = dict(r)
            seen = row.get("last_sign_in_at")
            waiting.append(
                {
                    "email": str(row.get("email") or ""),
                    "name": str(row.get("name") or ""),
                    "signed_up": row["created_at"].isoformat(),
                    "last_sign_in": seen.isoformat() if seen else None,
                    "stopped_at": stopped_at(row),
                }
            )
    top = counts.get("signups", 0)
    stages = []
    for key, label in FUNNEL_STAGES:
        n = counts.get(key, 0)
        stages.append(
            {
                "key": key,
                "label": label,
                "count": n,
                "pct_of_signups": round(100.0 * n / top, 1) if top else 0.0,
            }
        )
    return {
        "days": days,
        "stages": stages,
        "extras": [
            {"key": k, "label": label, "count": counts.get(k, 0)}
            for k, label in FUNNEL_EXTRAS
        ],
        "biggest_drop": biggest_drop(counts),
        "waiting": waiting,
        "goals": [
            {"key": k, "label": v, "count": goals.get(k, 0)} for k, v in GOALS.items()
        ],
    }
