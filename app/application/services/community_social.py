"""Social layer for the community feed.

- Shared trades: a post can carry a snapshot of one closed trade from the
  author's own journal. The snapshot is taken by the server, never typed by
  the user, and is marked verified only when the account syncs from the
  broker (EA or direct login).
- Follows and "helpful" reactions.
- Author names: a member's public trader profile (handle, name, avatar,
  verified badge) when they have turned it on; otherwise an anonymous label.
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime, timedelta
from typing import Any

VERIFIED_SYNC = timedelta(hours=24)

_TRADES: dict[str, dict[str, Any]] = {}
_FOLLOWS: set[tuple[str, str]] = set()
_LIKES: set[tuple[str, str]] = set()


_CREATE = """
CREATE TABLE IF NOT EXISTS public.community_post_trades (
  post_id uuid PRIMARY KEY REFERENCES public.community_posts (id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES public.users (id) ON DELETE CASCADE,
  trade jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS public.community_follows (
  follower_id uuid NOT NULL REFERENCES public.users (id) ON DELETE CASCADE,
  followee_id uuid NOT NULL REFERENCES public.users (id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (follower_id, followee_id)
);
CREATE INDEX IF NOT EXISTS community_follows_followee_idx
  ON public.community_follows (followee_id);
CREATE TABLE IF NOT EXISTS public.community_reactions (
  post_id uuid NOT NULL REFERENCES public.community_posts (id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES public.users (id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (post_id, user_id)
);
ALTER TABLE public.community_post_trades ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.community_follows ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.community_reactions ENABLE ROW LEVEL SECURITY
"""
_schema_ready = False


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


def _fetch(sql: str, *args: Any) -> list[dict[str, Any]]:
    from app.infrastructure.persistence.direct_postgres import fetch

    return fetch(sql, *args)


def _exec(sql: str, *args: Any) -> None:
    from app.infrastructure.persistence.direct_postgres import execute

    execute(sql, *args)


def reset_for_tests() -> None:
    _TRADES.clear()
    _FOLLOWS.clear()
    _LIKES.clear()


# ---- Shared trades -------------------------------------------------------


def _r_multiple(t: dict[str, Any]) -> float | None:
    try:
        op = float(t.get("open_price") or 0)
        cp = float(t.get("close_price") or 0)
        sl = float(t.get("sl") or 0)
    except (TypeError, ValueError):
        return None
    if not op or not cp or not sl or op == sl:
        return None
    sign = 1.0 if str(t.get("side")).lower() == "buy" else -1.0
    return round(sign * (cp - op) / abs(op - sl), 2)


def snapshot(
    trade: dict[str, Any], account: dict[str, Any], *, now: datetime | None = None
) -> dict[str, Any]:
    """Public card for a shared trade: percentages and R, never money."""
    from app.application.services.qf_connect import LIVE_SOURCES

    now = now or datetime.now(UTC)
    balance = account.get("balance")
    net = float(trade.get("net") or 0.0)
    pct = None
    if balance:
        start = float(balance) - net
        if start > 0:
            pct = round(100 * net / start, 2)
    last = account.get("last_sync_at")
    verified = bool(
        account.get("source") in LIVE_SOURCES
        and last
        and now - datetime.fromisoformat(str(last)) < VERIFIED_SYNC
    )
    return {
        "symbol": trade.get("symbol"),
        "side": str(trade.get("side") or "").lower(),
        "volume": trade.get("volume"),
        "open_time": trade.get("open_time"),
        "close_time": trade.get("close_time"),
        "open_price": trade.get("open_price"),
        "close_price": trade.get("close_price"),
        "sl": trade.get("sl"),
        "tp": trade.get("tp"),
        "result_pct": pct,
        "r_multiple": _r_multiple(trade),
        "outcome": "win" if net > 0 else "loss" if net < 0 else "breakeven",
        "account_type": account.get("trade_mode") or "unknown",
        "verified": verified,
    }


def shareable_trades(user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    """The user's recent closed trades that can be attached to a post."""
    from app.application.services import qf_connect as qc

    accounts = {a["id"]: a for a in qc.list_accounts(user_id)}
    out = []
    for t in qc.list_trades(user_id, days=90, limit=limit):
        acc = accounts.get(t["account_id"])
        if acc is None:
            continue
        out.append({"id": t["id"], **snapshot(t, acc)})
    return out


def attach_trade(post_id: str, user_id: str, trade_id: str) -> dict[str, Any] | None:
    from app.application.services import qf_connect as qc

    accounts = {a["id"]: a for a in qc.list_accounts(user_id)}
    trade = next(
        (t for t in qc.list_trades(user_id, days=365) if t["id"] == trade_id), None
    )
    if trade is None or trade["account_id"] not in accounts:
        return None
    snap = snapshot(trade, accounts[trade["account_id"]])
    if _db():
        _exec(
            "INSERT INTO public.community_post_trades (post_id, user_id, trade) "
            "VALUES ($1::uuid, $2::uuid, $3::jsonb) "
            "ON CONFLICT (post_id) DO UPDATE SET trade = EXCLUDED.trade",
            post_id,
            user_id,
            json.dumps(snap),
        )
    else:
        _TRADES[post_id] = snap
    return snap


def trades_for(post_ids: list[str]) -> dict[str, dict[str, Any]]:
    if not post_ids:
        return {}
    if _db():
        rows = _fetch(
            "SELECT post_id::text AS post_id, trade FROM public.community_post_trades "
            "WHERE post_id::text = ANY($1::text[])",
            post_ids,
        )
        out = {}
        for r in rows:
            t = r["trade"]
            out[r["post_id"]] = json.loads(t) if isinstance(t, str) else dict(t)
        return out
    return {p: _TRADES[p] for p in post_ids if p in _TRADES}


# ---- Follows -------------------------------------------------------------


def follow(follower_id: str, followee_id: str) -> None:
    if follower_id == followee_id:
        return
    if _db():
        _exec(
            "INSERT INTO public.community_follows (follower_id, followee_id) "
            "VALUES ($1::uuid, $2::uuid) ON CONFLICT DO NOTHING",
            follower_id,
            followee_id,
        )
    else:
        _FOLLOWS.add((follower_id, followee_id))


def unfollow(follower_id: str, followee_id: str) -> None:
    if _db():
        _exec(
            "DELETE FROM public.community_follows "
            "WHERE follower_id = $1::uuid AND followee_id = $2::uuid",
            follower_id,
            followee_id,
        )
    else:
        _FOLLOWS.discard((follower_id, followee_id))


def following(user_id: str) -> list[str]:
    if _db():
        rows = _fetch(
            "SELECT followee_id::text AS id FROM public.community_follows "
            "WHERE follower_id = $1::uuid",
            user_id,
        )
        return [r["id"] for r in rows]
    return [b for a, b in _FOLLOWS if a == user_id]


def follower_counts(user_ids: list[str]) -> dict[str, int]:
    if not user_ids:
        return {}
    if _db():
        rows = _fetch(
            "SELECT followee_id::text AS id, count(*)::int AS n "
            "FROM public.community_follows WHERE followee_id::text = ANY($1::text[]) "
            "GROUP BY followee_id",
            user_ids,
        )
        return {r["id"]: int(r["n"]) for r in rows}
    out: dict[str, int] = {}
    for _a, b in _FOLLOWS:
        if b in user_ids:
            out[b] = out.get(b, 0) + 1
    return out


# ---- Reactions -----------------------------------------------------------


def like(post_id: str, user_id: str) -> None:
    if _db():
        _exec(
            "INSERT INTO public.community_reactions (post_id, user_id) "
            "VALUES ($1::uuid, $2::uuid) ON CONFLICT DO NOTHING",
            post_id,
            user_id,
        )
    else:
        _LIKES.add((post_id, user_id))


def unlike(post_id: str, user_id: str) -> None:
    if _db():
        _exec(
            "DELETE FROM public.community_reactions "
            "WHERE post_id = $1::uuid AND user_id = $2::uuid",
            post_id,
            user_id,
        )
    else:
        _LIKES.discard((post_id, user_id))


def likes_for(post_ids: list[str], viewer_id: str) -> dict[str, dict[str, Any]]:
    if not post_ids:
        return {}
    if _db():
        rows = _fetch(
            "SELECT post_id::text AS id, count(*)::int AS n, "
            "bool_or(user_id::text = $2) AS mine "
            "FROM public.community_reactions WHERE post_id::text = ANY($1::text[]) "
            "GROUP BY post_id",
            post_ids,
            viewer_id,
        )
        return {r["id"]: {"count": int(r["n"]), "mine": bool(r["mine"])} for r in rows}
    out: dict[str, dict[str, Any]] = {}
    for p, u in _LIKES:
        if p in post_ids:
            row = out.setdefault(p, {"count": 0, "mine": False})
            row["count"] += 1
            row["mine"] = row["mine"] or u == viewer_id
    return out


# ---- Authors -------------------------------------------------------------


def authors(user_ids: list[str]) -> dict[str, dict[str, Any]]:
    """Public identity for members with a public trader profile turned on."""
    if not user_ids or not _db():
        return {}
    rows = _fetch(
        "SELECT pp.user_id::text AS id, pp.handle, "
        "coalesce(p.full_name, u.display_name) AS name, p.avatar_url "
        "FROM public.public_profiles pp "
        "JOIN public.users u ON u.id = pp.user_id "
        "LEFT JOIN public.user_profiles p ON p.user_id = pp.user_id "
        "WHERE pp.enabled AND pp.user_id::text = ANY($1::text[])",
        user_ids,
    )
    out = {}
    for r in rows:
        avatar = r.get("avatar_url")
        out[r["id"]] = {
            "handle": r["handle"],
            "name": r.get("name"),
            "avatar_url": (
                avatar if avatar and str(avatar).startswith("/api/") else None
            ),
        }
    return out


def enrich_feed(feed: dict[str, Any], viewer_id: str) -> dict[str, Any]:
    posts = feed.get("posts") or []
    ids = [p["post_id"] for p in posts]
    people = sorted(
        {p["author_id"] for p in posts}
        | {c["author_id"] for p in posts for c in p.get("comments") or []}
    )
    try:
        trades = trades_for(ids)
    except Exception:
        trades = {}
    try:
        likes = likes_for(ids, viewer_id)
    except Exception:
        likes = {}
    try:
        names = authors(people)
    except Exception:
        names = {}
    try:
        follows = set(following(viewer_id))
    except Exception:
        follows = set()
    for p in posts:
        p["trade"] = trades.get(p["post_id"])
        p["likes"] = likes.get(p["post_id"], {"count": 0, "mine": False})
        p["author"] = names.get(p["author_id"])
        p["following_author"] = p["author_id"] in follows
        for c in p.get("comments") or []:
            c["author"] = names.get(c["author_id"])
    feed["following"] = sorted(follows)
    return feed
