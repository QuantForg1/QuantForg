import asyncio

import pytest

from app.presentation.middleware.rate_limit import AuthRateLimitMiddleware

pytestmark = [pytest.mark.unit]


async def _ok_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"{}"})


def _call(mw, path, headers):
    statuses = []

    async def send(message):
        if message["type"] == "http.response.start":
            statuses.append(message["status"])

    async def receive():
        return {"type": "http.request", "body": b""}

    scope = {"type": "http", "method": "POST", "path": path, "headers": headers}
    asyncio.run(mw(scope, receive, send))
    return statuses[0]


def test_forged_forwarded_for_does_not_reset_the_limit() -> None:
    mw = AuthRateLimitMiddleware(_ok_app, limit=3)
    codes = [
        _call(
            mw,
            "/api/v1/auth/verify-email",
            [(b"x-forwarded-for", f"10.0.0.{i}, 203.0.113.9".encode())],
        )
        for i in range(5)
    ]
    assert codes == [200, 200, 200, 429, 429]


def test_real_ip_header_is_preferred() -> None:
    mw = AuthRateLimitMiddleware(_ok_app, limit=1)
    a = [(b"x-real-ip", b"198.51.100.1"), (b"x-forwarded-for", b"1.1.1.1")]
    b = [(b"x-real-ip", b"198.51.100.2"), (b"x-forwarded-for", b"1.1.1.1")]
    assert _call(mw, "/api/v1/auth/login", a) == 200
    assert _call(mw, "/api/v1/auth/login", b) == 200
    assert _call(mw, "/api/v1/auth/login", a) == 429


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/auth/resend-verification",
        "/api/v1/auth/mfa/verify",
        "/api/v1/contact/leads",
        "/api/v1/email/unsubscribe",
    ],
)
def test_sensitive_public_paths_are_limited(path: str) -> None:
    mw = AuthRateLimitMiddleware(_ok_app, limit=1)
    h = [(b"x-real-ip", b"198.51.100.7")]
    assert _call(mw, path, h) == 200
    assert _call(mw, path, h) == 429
