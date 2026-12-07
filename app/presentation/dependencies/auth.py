"""Authentication and authorization FastAPI dependencies."""

from __future__ import annotations

import base64
import hashlib
import json
import time
from collections.abc import Callable, Coroutine
from dataclasses import replace
from typing import Annotated, Any
from uuid import UUID

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.application.dto.auth import AuthUserDTO
from app.application.services.auth_service import AuthService
from app.application.use_cases.auth import (
    ChangePasswordUseCase,
    CompleteOAuthUseCase,
    GetCurrentUserUseCase,
    LoginUseCase,
    LogoutUseCase,
    MfaChallengeUseCase,
    MfaEnrollUseCase,
    MfaRecoveryConsumeUseCase,
    MfaRecoveryGenerateUseCase,
    MfaStatusUseCase,
    MfaUnenrollUseCase,
    MfaVerifyUseCase,
    RefreshSessionUseCase,
    RegisterWithEmailUseCase,
    RequestPasswordResetUseCase,
    ResendVerificationUseCase,
    StartOAuthUseCase,
    VerifyEmailUseCase,
)
from app.application.use_cases.record_audit_event import RecordAuditEventUseCase
from app.domain.enums.user import UserRole
from app.domain.exceptions.auth import AuthenticationError, AuthorizationError
from app.domain.interfaces.unit_of_work import UnitOfWorkFactory
from app.infrastructure.auth.mfa_recovery import MfaRecoveryCodeStore
from app.infrastructure.auth.supabase_auth import SupabaseAuthAdapter
from core.config.settings import Settings, get_settings
from core.di.container import get_container

_bearer = HTTPBearer(auto_error=False)


def get_client_meta(request: Request) -> tuple[str, str]:
    """Return ``(ip_address, user_agent)`` for audit logging."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        ip = forwarded.split(",", 1)[0].strip()
    else:
        ip = request.client.host if request.client else ""
    user_agent = request.headers.get("user-agent", "")
    return ip, user_agent


def get_access_token(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> str:
    """Resolve Bearer token from middleware state or Authorization header."""
    token = getattr(request.state, "access_token", None)
    if isinstance(token, str) and token:
        return token
    if credentials is not None and credentials.credentials:
        return credentials.credentials
    raise AuthenticationError(
        "Missing bearer access token",
        code="missing_token",
    )


def _ensure_auth_infrastructure(container: Any) -> Any:
    """Lazily initialise Supabase identity dependencies before serving auth.

    Railway serves health and core routes before deferred infrastructure boot.
    Auth must not return HTTP 500 merely because the background startup task
    has not reached Supabase yet.
    """
    if container.supabase is None:
        if not container.settings.supabase_configured:
            raise RuntimeError("Supabase Auth is not configured")
        from app.infrastructure.supabase.client import SupabaseClient

        supabase = SupabaseClient(container.settings)
        supabase.connect()
        container.supabase = supabase

    if container.uow_factory is None:
        from app.infrastructure.persistence.factory import build_persistence_factories

        persistence = build_persistence_factories(
            container.settings,
            container.database,
            supabase=container.supabase,
        )
        container.uow_factory = persistence.get("uow_factory")

    if container.uow_factory is None:
        raise RuntimeError("Identity unit of work is not available")
    return container


def get_uow_factory() -> UnitOfWorkFactory:
    container = _ensure_auth_infrastructure(get_container())
    return container.uow_factory  # type: ignore[no-any-return]


def get_auth_provider() -> SupabaseAuthAdapter:
    container = _ensure_auth_infrastructure(get_container())
    return SupabaseAuthAdapter(container.require_supabase())


def get_auth_service(
    settings: Annotated[Settings, Depends(get_settings)],
) -> AuthService:
    auth = get_auth_provider()
    uow_factory = get_uow_factory()
    audit = RecordAuditEventUseCase(uow_factory=uow_factory)
    redirect = settings.auth_redirect_url
    container = get_container()
    recovery = MfaRecoveryCodeStore(container.require_supabase(), settings)
    return AuthService(
        register_email=RegisterWithEmailUseCase(
            auth=auth, uow_factory=uow_factory, audit=audit
        ),
        login=LoginUseCase(auth=auth, uow_factory=uow_factory, audit=audit),
        logout=LogoutUseCase(auth=auth, audit=audit),
        refresh=RefreshSessionUseCase(auth=auth, uow_factory=uow_factory),
        verify_email=VerifyEmailUseCase(
            auth=auth, uow_factory=uow_factory, audit=audit
        ),
        resend_verification=ResendVerificationUseCase(auth=auth, audit=audit),
        request_password_reset=RequestPasswordResetUseCase(
            auth=auth, audit=audit, default_redirect_to=redirect
        ),
        change_password=ChangePasswordUseCase(auth=auth, audit=audit),
        start_oauth=StartOAuthUseCase(auth=auth, default_redirect_to=redirect),
        complete_oauth=CompleteOAuthUseCase(
            auth=auth,
            uow_factory=uow_factory,
            audit=audit,
            default_redirect_to=redirect,
        ),
        get_current_user=GetCurrentUserUseCase(auth=auth, uow_factory=uow_factory),
        mfa_status=MfaStatusUseCase(auth=auth),
        mfa_enroll=MfaEnrollUseCase(auth=auth, audit=audit),
        mfa_challenge=MfaChallengeUseCase(auth=auth),
        mfa_verify=MfaVerifyUseCase(
            auth=auth, uow_factory=uow_factory, audit=audit, recovery=recovery
        ),
        mfa_unenroll=MfaUnenrollUseCase(auth=auth, audit=audit),
        mfa_recovery_generate=MfaRecoveryGenerateUseCase(
            recovery=recovery, audit=audit
        ),
        mfa_recovery_consume=MfaRecoveryConsumeUseCase(
            auth=auth, recovery=recovery, uow_factory=uow_factory, audit=audit
        ),
    )


# Every authenticated request verified the token with Supabase over the
# network and re-synced the profile (~1-1.6 s each in Production, 16 Nov).
# A verified result is reused briefly per token. The TTL bounds how long a
# revoked token or a role/status change can lag; logout evicts immediately.
_USER_CACHE_TTL_S = 60.0
_USER_CACHE_MAX = 2048
_user_cache: dict[str, tuple[float, AuthUserDTO]] = {}


def _token_key(access_token: str) -> str:
    return hashlib.sha256(access_token.encode("utf-8")).hexdigest()


def _token_expiry(access_token: str) -> float | None:
    """``exp`` claim (already verified upstream); None when unreadable."""
    try:
        payload = access_token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        exp = json.loads(base64.urlsafe_b64decode(payload)).get("exp")
        return float(exp) if exp is not None else None
    except Exception:
        return None


def evict_cached_user(access_token: str) -> None:
    _user_cache.pop(_token_key(access_token), None)


def clear_user_cache() -> None:
    _user_cache.clear()


async def get_current_user(
    access_token: Annotated[str, Depends(get_access_token)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> AuthUserDTO:
    key = _token_key(access_token)
    now = time.monotonic()
    hit = _user_cache.get(key)
    if hit is not None and hit[0] > now:
        exp = _token_expiry(access_token)
        if exp is None or exp > time.time():
            return hit[1]
        _user_cache.pop(key, None)
    user = await auth_service.me(access_token=access_token)
    if len(_user_cache) >= _USER_CACHE_MAX:
        for stale in [k for k, v in _user_cache.items() if v[0] <= now]:
            _user_cache.pop(stale, None)
        if len(_user_cache) >= _USER_CACHE_MAX:
            _user_cache.clear()
    _user_cache[key] = (now + _USER_CACHE_TTL_S, user)
    return user


def require_roles(
    *roles: UserRole,
) -> Callable[..., Coroutine[Any, Any, AuthUserDTO]]:
    """Dependency factory enforcing role-based authorization.

    Permission source: ``public.users.role`` via AuthUserDTO (same values the
    frontend reads from ``/auth/me`` / session.user.role).
    """

    async def _dependency(
        user: Annotated[AuthUserDTO, Depends(get_current_user)],
    ) -> AuthUserDTO:
        from app.domain.identity.designated_owner import is_designated_owner_email
        from core.logging import get_logger

        allowed = {role.value for role in roles}
        actual = str(getattr(user, "role", "") or "").strip().lower()
        designated = is_designated_owner_email(getattr(user, "email", ""))
        if actual in {"owner", "admin"} and not designated:
            user = replace(user, role=UserRole.TRADER.value)
            actual = UserRole.TRADER.value
        if actual not in allowed:
            get_logger(__name__).warning(
                "authorization_denied",
                code="insufficient_role",
                user_id=str(user.id),
                email=user.email,
                actual_role=actual,
                required_roles=sorted(allowed),
                deny_file="app/presentation/dependencies/auth.py",
                deny_function="require_roles._dependency",
            )
            raise AuthorizationError(
                "Insufficient role for this operation",
                code="insufficient_role",
                details={
                    "required_roles": sorted(allowed),
                    "actual_role": actual,
                    "user_id": str(user.id),
                    "deny_at": "app/presentation/dependencies/auth.py:require_roles",
                },
            )
        return user

    return _dependency


CurrentUser = Annotated[AuthUserDTO, Depends(get_current_user)]
AccessToken = Annotated[str, Depends(get_access_token)]


def actor_id(user: AuthUserDTO | None) -> UUID | None:
    return user.id if user is not None else None
