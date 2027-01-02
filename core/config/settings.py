"""Pydantic Settings for QuantForg.

Configuration is the single source of truth for runtime behaviour.
Every setting is typed, validated, and documented. Secrets are never
hard-coded — they must come from the environment or a ``.env`` file.
"""

from __future__ import annotations

import os
from enum import StrEnum
from functools import lru_cache
from typing import Annotated, Any

from pydantic import (
    AliasChoices,
    Field,
    SecretStr,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class AppEnvironment(StrEnum):
    """Supported runtime environments."""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"


class Settings(BaseSettings):
    """Root application settings.

    Loaded once at process start and shared via :func:`get_settings`.
    Environment variables take precedence over ``.env`` file values.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        validate_default=True,
        populate_by_name=True,
    )

    # -- Application ----------------------------------------------------------
    app_name: Annotated[str, Field(description="Human-readable application name")] = (
        "QuantForg"
    )
    app_version: Annotated[str, Field(description="Semantic version string")] = "1.0.1"
    app_env: Annotated[
        AppEnvironment,
        Field(
            description="Runtime environment selector",
            validation_alias=AliasChoices("APP_ENV", "ENVIRONMENT", "app_env"),
        ),
    ] = AppEnvironment.DEVELOPMENT
    debug: Annotated[bool, Field(description="Enable debug mode")] = False
    api_prefix: Annotated[str, Field(description="URL prefix for all API routes")] = (
        "/api/v1"
    )
    allowed_hosts: Annotated[
        list[str],
        NoDecode,
        Field(
            description=(
                "Trusted hostnames for Host header validation "
                "(ALLOWED_HOSTS). Production never uses '*'; "
                "defaults derive from RAILWAY_PUBLIC_DOMAIN."
            ),
            validation_alias=AliasChoices("ALLOWED_HOSTS", "allowed_hosts"),
        ),
    ] = ["*"]
    cors_origins: Annotated[
        list[str],
        NoDecode,
        Field(
            description=(
                "Allowed CORS origins (CORS_ORIGINS / CORS_ALLOWED_ORIGINS). "
                "Wildcards are stripped; production uses an explicit allowlist."
            ),
            validation_alias=AliasChoices(
                "CORS_ORIGINS",
                "CORS_ALLOWED_ORIGINS",
                "cors_origins",
            ),
        ),
    ] = ["http://localhost:3000", "http://localhost:8000"]
    docs_enabled: Annotated[
        bool,
        Field(description="Expose /docs, /redoc, and /openapi.json"),
    ] = True
    railway_public_domain: Annotated[
        str | None,
        Field(
            default=None,
            description="Railway public hostname (RAILWAY_PUBLIC_DOMAIN)",
            validation_alias=AliasChoices(
                "RAILWAY_PUBLIC_DOMAIN", "railway_public_domain"
            ),
        ),
    ] = None

    # -- Server ---------------------------------------------------------------
    host: Annotated[str, Field(description="Bind address")] = "0.0.0.0"
    port: Annotated[int, Field(ge=1, le=65535, description="Bind port")] = 8000
    workers: Annotated[int, Field(ge=1, description="Uvicorn worker count")] = 1
    reload: Annotated[bool, Field(description="Enable auto-reload (dev only)")] = False
    # When False (default), /health and /health/ready return HTTP 200 even if
    # optional/critical deps are degraded — required for Railway edge probes.
    health_http_strict: Annotated[
        bool,
        Field(
            description=(
                "If True, unhealthy dependencies yield HTTP 503 on /health and "
                "/health/ready. If False, always HTTP 200 with status in body."
            )
        ),
    ] = False

    # -- Logging --------------------------------------------------------------
    log_level: Annotated[
        str,
        Field(description="Root log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)"),
    ] = "INFO"
    log_format: Annotated[
        str,
        Field(description="Log renderer: 'console' or 'json'"),
    ] = "json"
    log_json: Annotated[
        bool,
        Field(description="Force JSON structured logging"),
    ] = True

    # -- PostgreSQL -----------------------------------------------------------
    postgres_host: Annotated[str, Field(description="PostgreSQL hostname")] = (
        "localhost"
    )
    postgres_port: Annotated[
        int, Field(ge=1, le=65535, description="PostgreSQL port")
    ] = 5432
    postgres_user: Annotated[str, Field(description="PostgreSQL username")] = (
        "quantforg"
    )
    postgres_password: Annotated[
        SecretStr, Field(description="PostgreSQL password")
    ] = SecretStr("quantforg_dev_password_change_me")
    postgres_db: Annotated[str, Field(description="PostgreSQL database name")] = (
        "quantforg"
    )
    postgres_pool_size: Annotated[
        int, Field(ge=1, description="SQLAlchemy connection pool size")
    ] = 5
    postgres_max_overflow: Annotated[
        int, Field(ge=0, description="SQLAlchemy pool max overflow")
    ] = 10
    postgres_echo: Annotated[bool, Field(description="Echo SQL statements to log")] = (
        False
    )
    postgres_ssl: Annotated[
        bool | None,
        Field(
            description=(
                "Force TLS for Postgres (asyncpg). None = auto from DATABASE_URL "
                "sslmode / known managed hosts"
            )
        ),
    ] = None
    database_url_override: Annotated[
        str | None,
        Field(
            default=None,
            description="Full Postgres DSN from the platform (DATABASE_URL)",
            validation_alias=AliasChoices(
                "DATABASE_URL",
                "SUPABASE_DB_URL",
                "database_url_override",
            ),
        ),
    ] = None

    # -- Supabase -------------------------------------------------------------
    supabase_url: Annotated[
        str,
        Field(description="Supabase project URL (https://xxxx.supabase.co)"),
    ] = ""
    supabase_publishable_key: Annotated[
        SecretStr | None,
        Field(description="Supabase publishable API key (preferred)"),
    ] = None
    supabase_anon_key: Annotated[
        SecretStr | None,
        Field(description="Supabase legacy anon JWT (fallback)"),
    ] = None
    supabase_service_role_key: Annotated[
        SecretStr | None,
        Field(
            description=(
                "Supabase service-role key for server-side profile sync "
                "(never expose to clients)"
            )
        ),
    ] = None
    supabase_db_password: Annotated[
        SecretStr | None,
        Field(
            default=None,
            description=(
                "Supabase database password used to compose DATABASE_URL when "
                "DATABASE_URL is unset (pooler session mode)"
            ),
            validation_alias=AliasChoices(
                "SUPABASE_DB_PASSWORD",
                "supabase_db_password",
            ),
        ),
    ] = None
    auth_redirect_url: Annotated[
        str,
        Field(description="Default redirect URL for OAuth and password reset"),
    ] = "http://localhost:3000/auth/callback"
    auth_oauth_enabled: Annotated[
        bool,
        Field(description="Expose Google/GitHub OAuth endpoints"),
    ] = True

    # -- SaaS billing (NOWPayments LIVE only) ---------------------------------
    nowpayments_api_key: Annotated[
        SecretStr | None,
        Field(
            default=None,
            description="NOWPayments LIVE API key (server-side only)",
            validation_alias=AliasChoices(
                "NOWPAYMENTS_API_KEY",
                "nowpayments_api_key",
            ),
        ),
    ] = None
    nowpayments_ipn_secret: Annotated[
        SecretStr | None,
        Field(
            default=None,
            description="NOWPayments LIVE IPN secret for x-nowpayments-sig",
            validation_alias=AliasChoices(
                "NOWPAYMENTS_IPN_SECRET",
                "nowpayments_ipn_secret",
            ),
        ),
    ] = None
    didit_api_key: Annotated[
        SecretStr | None,
        Field(
            default=None,
            description="Didit API key. Empty keeps identity checks off.",
            validation_alias=AliasChoices("DIDIT_API_KEY", "didit_api_key"),
        ),
    ]
    didit_workflow_id: Annotated[
        str | None,
        Field(
            default=None,
            description="Didit workflow used for customer identity checks.",
            validation_alias=AliasChoices("DIDIT_WORKFLOW_ID", "didit_workflow_id"),
        ),
    ]
    didit_webhook_secret: Annotated[
        SecretStr | None,
        Field(
            default=None,
            description="Signing secret of the Didit webhook. Checked when set.",
            validation_alias=AliasChoices(
                "DIDIT_WEBHOOK_SECRET", "didit_webhook_secret"
            ),
        ),
    ]
    mt5_demo_api_token: Annotated[
        SecretStr | None,
        Field(
            default=None,
            description="MetaApi token that opens MT5 demo accounts.",
            validation_alias=AliasChoices("MT5_DEMO_API_TOKEN", "mt5_demo_api_token"),
        ),
    ]
    mt5_demo_server: Annotated[
        str | None,
        Field(
            default=None,
            description="MT5 demo server the accounts are opened on.",
            validation_alias=AliasChoices("MT5_DEMO_SERVER", "mt5_demo_server"),
        ),
    ]
    mt5_demo_account_type: Annotated[
        str | None,
        Field(
            default=None,
            description="Account type name, as the MT5 app shows it.",
            validation_alias=AliasChoices(
                "MT5_DEMO_ACCOUNT_TYPE", "mt5_demo_account_type"
            ),
        ),
    ]
    mt5_demo_company: Annotated[
        str | None,
        Field(
            default=None,
            description="Broker company that runs the demo server.",
            validation_alias=AliasChoices("MT5_DEMO_COMPANY", "mt5_demo_company"),
        ),
    ]
    wallet_deposits_open: Annotated[
        bool,
        Field(
            default=False,
            description="Lets clients deposit, once the licence is recorded too.",
            validation_alias=AliasChoices(
                "WALLET_DEPOSITS_OPEN", "wallet_deposits_open"
            ),
        ),
    ]
    binance_pay_api_key: Annotated[
        SecretStr | None,
        Field(
            default=None,
            description="Binance Pay merchant API key. Empty keeps the method off.",
            validation_alias=AliasChoices("BINANCE_PAY_API_KEY", "binance_pay_api_key"),
        ),
    ]
    binance_pay_secret_key: Annotated[
        SecretStr | None,
        Field(
            default=None,
            description="Binance Pay merchant secret key.",
            validation_alias=AliasChoices(
                "BINANCE_PAY_SECRET_KEY", "binance_pay_secret_key"
            ),
        ),
    ]
    nowpayments_api_base: Annotated[
        str,
        Field(
            description="NOWPayments API base URL (LIVE only — sandbox forbidden)",
            validation_alias=AliasChoices(
                "NOWPAYMENTS_API_BASE",
                "nowpayments_api_base",
            ),
        ),
    ] = "https://api.nowpayments.io/v1"
    public_app_url: Annotated[
        str,
        Field(
            description="Public frontend origin for billing redirects",
            validation_alias=AliasChoices("PUBLIC_APP_URL", "public_app_url"),
        ),
    ] = "https://www.quantforg.com"
    public_api_url: Annotated[
        str,
        Field(
            description="Public API origin including /api/v1 for IPN callbacks",
            validation_alias=AliasChoices("PUBLIC_API_URL", "public_api_url"),
        ),
    ] = "https://quantforg-production.up.railway.app/api/v1"
    billing_period_days: Annotated[
        int,
        Field(ge=1, le=366, description="Paid subscription period length in days"),
    ] = 30
    billing_grace_days: Annotated[
        int,
        Field(
            ge=0,
            le=30,
            description="Grace days after period_end before entitlement expires",
        ),
    ] = 2
    billing_trial_days: Annotated[
        int,
        Field(
            ge=1,
            le=30,
            description="Free Starter trial length in calendar days (UTC)",
            validation_alias=AliasChoices(
                "BILLING_TRIAL_DAYS",
                "billing_trial_days",
            ),
        ),
    ] = 7
    billing_live_checkout_enabled: Annotated[
        bool,
        Field(
            description=(
                "Open real-money checkout to customers. Keep false until the "
                "payment provider has approved the account and business "
                "verification is complete (owner instruction, 17 Nov 2026)."
            ),
            validation_alias=AliasChoices(
                "BILLING_LIVE_CHECKOUT_ENABLED",
                "billing_live_checkout_enabled",
            ),
        ),
    ] = False
    live_auto_resume_enabled: Annotated[
        bool,
        Field(
            description=(
                "Allow LIVE trading to re-ENABLE itself after a restart or safety "
                "pause once probes pass. Keep false: the robot stays PAUSED until "
                "the owner resumes it explicitly (owner instruction, 17 Nov 2026)."
            ),
            validation_alias=AliasChoices(
                "LIVE_AUTO_RESUME_ENABLED",
                "live_auto_resume_enabled",
            ),
        ),
    ] = False
    billing_cron_secret: Annotated[
        SecretStr | None,
        Field(
            default=None,
            description="Shared secret for billing reconciliation cron endpoints",
            validation_alias=AliasChoices(
                "BILLING_CRON_SECRET",
                "billing_cron_secret",
            ),
        ),
    ] = None
    billing_reconcile_interval_seconds: Annotated[
        int,
        Field(
            ge=60,
            le=86400,
            description="In-process interval for trial/email reconciliation loop",
            validation_alias=AliasChoices(
                "BILLING_RECONCILE_INTERVAL_SECONDS",
                "billing_reconcile_interval_seconds",
            ),
        ),
    ] = 3600
    resend_api_key: Annotated[
        SecretStr | None,
        Field(
            default=None,
            description="Resend API key for transactional billing email delivery",
            validation_alias=AliasChoices("RESEND_API_KEY", "resend_api_key"),
        ),
    ] = None
    billing_email_from: Annotated[
        str,
        Field(
            description="From address for transactional billing emails",
            validation_alias=AliasChoices(
                "BILLING_EMAIL_FROM",
                "billing_email_from",
            ),
        ),
    ] = "QuantForg <noreply@quantforg.com>"

    # -- Redis ----------------------------------------------------------------
    redis_host: Annotated[str, Field(description="Redis hostname")] = "localhost"
    redis_port: Annotated[int, Field(ge=1, le=65535, description="Redis port")] = 6379
    redis_db: Annotated[int, Field(ge=0, description="Redis database index")] = 0
    redis_password: Annotated[
        SecretStr | None, Field(description="Redis password (optional)")
    ] = None
    redis_ssl: Annotated[bool, Field(description="Use TLS for Redis")] = False
    redis_pool_size: Annotated[
        int, Field(ge=1, description="Redis connection pool size")
    ] = 10
    redis_url_override: Annotated[
        str | None,
        Field(
            default=None,
            description="Full Redis DSN from the platform (REDIS_URL)",
            validation_alias=AliasChoices("REDIS_URL", "redis_url_override"),
        ),
    ] = None

    # -- Security -------------------------------------------------------------
    secret_key: Annotated[
        SecretStr,
        Field(
            min_length=32,
            description="Application secret key for signing tokens",
        ),
    ] = SecretStr("change-me-to-a-long-random-secret-key-at-least-64-chars")
    encryption_key_version: Annotated[
        int,
        Field(ge=1, description="Active AES-256-GCM credential key version"),
    ] = 1
    credential_encryption_previous_keys: Annotated[
        list[SecretStr],
        NoDecode,
        Field(
            default_factory=list,
            description="Prior credential encryption secrets for key rotation",
        ),
    ]
    access_token_expire_minutes: Annotated[
        int, Field(ge=1, description="JWT access token lifetime in minutes")
    ] = 30
    algorithm: Annotated[str, Field(description="JWT signing algorithm")] = "HS256"

    # -- Observability --------------------------------------------------------
    health_check_timeout_seconds: Annotated[
        float, Field(gt=0, description="Health check probe timeout")
    ] = 5.0

    # -- MT5 Adapter (connection layer) --------------------------------------
    mt5_enabled: Annotated[
        bool,
        Field(description="Register the MT5 connection-layer adapter"),
    ] = True
    mt5_use_mock: Annotated[
        bool,
        Field(
            description=(
                "Use MockMT5Client instead of a live MetaTrader5 terminal "
                "(required for CI / non-Windows)"
            )
        ),
    ] = True
    mt5_terminal_path: Annotated[
        str,
        Field(description="Optional path to the MetaTrader 5 terminal"),
    ] = ""
    mt5_connect_timeout_seconds: Annotated[
        float,
        Field(gt=0, description="MT5 connect timeout in seconds"),
    ] = 60.0
    gold_only_mode: Annotated[
        bool,
        Field(
            description=(
                "Authoritative autonomous execution universe when "
                "EXECUTION_UNIVERSE_MODE=GOLD_ONLY. When true, only "
                "XAUUSD_i (catalogue gold) may be scanned, focused, or executed. "
                "Takes precedence over multi_symbol_enabled and Alpha."
            ),
            validation_alias=AliasChoices("GOLD_ONLY_MODE", "gold_only_mode"),
        ),
    ] = True
    execution_universe_mode: Annotated[
        str,
        Field(
            description=(
                "GOLD_ONLY (XAUUSD only) or BROKER_DISCOVERED (live catalogue). "
                "Production preserves GOLD_ONLY when set; explicit "
                "BROKER_DISCOVERED lifts the gold clamp. Invalid production "
                "values fail closed (empty live universe)."
            ),
            validation_alias=AliasChoices(
                "EXECUTION_UNIVERSE_MODE", "execution_universe_mode"
            ),
        ),
    ] = "GOLD_ONLY"
    multi_symbol_enabled: Annotated[
        bool,
        Field(
            description=(
                "Allow non-gold symbols when gold_only_mode is explicitly false. "
                "Does not override GOLD_ONLY_MODE=true."
            ),
            validation_alias=AliasChoices(
                "MULTI_SYMBOL_ENABLED", "multi_symbol_enabled"
            ),
        ),
    ] = False
    institutional_alpha_enabled: Annotated[
        bool,
        Field(
            description=(
                "Enable Institutional Alpha Engine (ranked analysis). "
                "Does not expand the autonomous execution universe when "
                "gold_only_mode is true."
            ),
            validation_alias=AliasChoices(
                "INSTITUTIONAL_ALPHA_ENABLED", "institutional_alpha_enabled"
            ),
        ),
    ] = False
    default_trading_symbol: Annotated[
        str,
        Field(
            description="Default broker symbol when gold-only mode is active",
            validation_alias=AliasChoices(
                "DEFAULT_TRADING_SYMBOL", "default_trading_symbol"
            ),
        ),
    ] = "XAUUSD"
    mt5_gateway_base_url: Annotated[
        str,
        Field(
            description=(
                "Windows MT5 Gateway base URL for Railway→Gateway data plane "
                "(e.g. https://win-mt5.internal:8765). Empty = use in-process mock."
            ),
            validation_alias=AliasChoices(
                "MT5_GATEWAY_BASE_URL",
                "mt5_gateway_base_url",
            ),
        ),
    ] = ""
    mt5_gateway_caller_token: Annotated[
        str,
        Field(
            description=(
                "Shared gateway bearer token used by the API to call the Windows "
                "gateway. Must match host MT5_GATEWAY_TOKEN. Not a broker password."
            ),
            validation_alias=AliasChoices(
                "MT5_GATEWAY_CALLER_TOKEN",
                "mt5_gateway_caller_token",
                # Operators often set the Windows name on Railway by mistake.
                # Accept it so Authorization / X-Gateway-Token are actually sent.
                "MT5_GATEWAY_TOKEN",
                "mt5_gateway_token",
            ),
        ),
    ] = ""

    # -- Execution Gateway ---------------------------------------------------
    execution_enabled: Annotated[
        bool,
        Field(
            description=(
                "Allow MT5 Execution Gateway order_send when a Windows gateway "
                "is configured. Requires EXECUTION_ENABLED=true. "
                "Never invents fills; MockMT5Client cannot live-send."
            ),
            validation_alias=AliasChoices("EXECUTION_ENABLED", "execution_enabled"),
        ),
    ] = False

    # -- Trust Engine (read-only performance; never places orders) -----------
    trust_engine_enabled: Annotated[
        bool,
        Field(
            description=(
                "Expose GET /api/v1/trust/performance for the signed-in user. "
                "Read-only broker history and account snapshot. Does not place, "
                "modify, or close trades and does not change risk policy. "
                "Off until explicitly enabled."
            ),
            validation_alias=AliasChoices(
                "TRUST_ENGINE_ENABLED", "trust_engine_enabled"
            ),
        ),
    ] = False

    # -- Market observation (read-only; never places orders) -----------------
    market_observation_enabled: Annotated[
        bool,
        Field(
            description=(
                "Expose GET /api/v1/market-observation/{symbol}. "
                "Reads a public quote and returns an observation. "
                "Does not place, modify, or close trades and does not "
                "change strategy selection or risk policy. Off until enabled."
            ),
            validation_alias=AliasChoices(
                "MARKET_OBSERVATION_ENABLED",
                "market_observation_enabled",
            ),
        ),
    ] = False

    # -- Trade explanation (catalog text only; never overrides execution) ----
    trade_explanation_enabled: Annotated[
        bool,
        Field(
            description=(
                "Expose GET /api/v1/trade-explanations. "
                "Renders catalog text for stored reasons when a user-scoped "
                "log is attached. Does not place orders or override decisions. "
                "Off until enabled."
            ),
            validation_alias=AliasChoices(
                "TRADE_EXPLANATION_ENABLED",
                "trade_explanation_enabled",
            ),
        ),
    ] = False

    risk_intelligence_enabled: Annotated[
        bool,
        Field(
            description=(
                "Expose GET /api/v1/risk-intelligence/insight. "
                "Read-only. Does not change risk settings or place orders."
            ),
            validation_alias=AliasChoices(
                "RISK_INTELLIGENCE_ENABLED",
                "risk_intelligence_enabled",
            ),
        ),
    ] = False
    reliability_center_enabled: Annotated[
        bool,
        Field(
            description=(
                "Expose GET /api/v1/reliability/status. "
                "Does not restart the gateway or place orders."
            ),
            validation_alias=AliasChoices(
                "RELIABILITY_CENTER_ENABLED",
                "reliability_center_enabled",
            ),
        ),
    ] = False
    trading_coach_enabled: Annotated[
        bool,
        Field(
            description=(
                "Expose GET /api/v1/trading-coach/answer. "
                "Answers stay unavailable until a server-side record exists. "
                "Does not place orders or change settings."
            ),
            validation_alias=AliasChoices(
                "TRADING_COACH_ENABLED",
                "trading_coach_enabled",
            ),
        ),
    ] = False
    referral_enabled: Annotated[
        bool,
        Field(
            description=(
                "Expose /api/v1/referrals. Codes and attributions are stored. "
                "Reward amounts stay empty until a payout ledger exists. "
                "Off until enabled."
            ),
            validation_alias=AliasChoices("REFERRAL_ENABLED", "referral_enabled"),
        ),
    ] = False
    community_enabled: Annotated[
        bool,
        Field(
            description=(
                "Expose /api/v1/community. Customers can only change their "
                "own posts unless the server marks the caller as a moderator. "
                "Off until enabled."
            ),
            validation_alias=AliasChoices("COMMUNITY_ENABLED", "community_enabled"),
        ),
    ] = False

    # -- OpenAI advisor (ADR-0015 — never places orders; no Gemini) ----------
    openai_enabled: Annotated[
        bool,
        Field(
            description=(
                "Enable OpenAI Responses API advisor. Advice is non-authoritative "
                "and cannot bypass risk or call order_send."
            ),
            validation_alias=AliasChoices("OPENAI_ENABLED", "openai_enabled"),
        ),
    ] = False
    openai_api_key: Annotated[
        SecretStr | None,
        Field(
            description="OpenAI API key (server-side only). Never log or expose.",
            validation_alias=AliasChoices("OPENAI_API_KEY", "openai_api_key"),
        ),
    ] = None
    openai_model: Annotated[
        str,
        Field(
            description=(
                "OpenAI Responses model id (e.g. gpt-5.4-mini). "
                "Override via OPENAI_MODEL; do not invent undocumented names."
            ),
            validation_alias=AliasChoices("OPENAI_MODEL", "openai_model"),
        ),
    ] = "gpt-5.4-mini"
    openai_base_url: Annotated[
        str,
        Field(
            description="OpenAI API base URL (default https://api.openai.com/v1)",
            validation_alias=AliasChoices("OPENAI_BASE_URL", "openai_base_url"),
        ),
    ] = "https://api.openai.com/v1"
    openai_timeout_seconds: Annotated[
        float,
        Field(
            gt=0,
            description="OpenAI HTTP timeout seconds",
            validation_alias=AliasChoices(
                "OPENAI_TIMEOUT_SECONDS", "openai_timeout_seconds"
            ),
        ),
    ] = 20.0
    openai_max_retries: Annotated[
        int,
        Field(
            ge=0,
            le=2,
            description="Bounded retries for transient OpenAI failures (0-2)",
            validation_alias=AliasChoices("OPENAI_MAX_RETRIES", "openai_max_retries"),
        ),
    ] = 1

    # -- Telegram observability (never on the trading path) -----------------
    telegram_enabled: Annotated[
        bool,
        Field(
            description=(
                "Enable outbound Telegram notifications. Delivery is "
                "asynchronous and fail-open: Telegram errors never affect "
                "orders, risk, OMS, or the ITE loop."
            ),
            validation_alias=AliasChoices("TELEGRAM_ENABLED", "telegram_enabled"),
        ),
    ] = False
    telegram_bot_token: Annotated[
        SecretStr | None,
        Field(
            description=(
                "Telegram Bot API token. Never log, print, or expose via API."
            ),
            validation_alias=AliasChoices(
                "TELEGRAM_BOT_TOKEN",
                "telegram_bot_token",
            ),
        ),
    ] = None
    telegram_chat_id: Annotated[
        str,
        Field(
            description=(
                "Telegram destination chat id or @channel username "
                "(e.g. @QuantForgSignals)."
            ),
            validation_alias=AliasChoices("TELEGRAM_CHAT_ID", "telegram_chat_id"),
        ),
    ] = ""
    telegram_operator_chat_id: Annotated[
        str,
        Field(
            description=(
                "Private operator chat id for robot alerts (never the public "
                "signals channel). Empty = alerts are logged only."
            ),
            validation_alias=AliasChoices(
                "TELEGRAM_OPERATOR_CHAT_ID", "telegram_operator_chat_id"
            ),
        ),
    ] = ""

    # -- Jimvio webhook (observability only — never on the trading path) ----
    jimvio_enabled: Annotated[
        bool,
        Field(
            description=(
                "Enable outbound Jimvio webhook publishing. Delivery is "
                "asynchronous and fail-open: Jimvio errors never affect "
                "orders, risk, OMS, Telegram, or the ITE loop."
            ),
            validation_alias=AliasChoices("JIMVIO_ENABLED", "jimvio_enabled"),
        ),
    ] = False
    jimvio_webhook_url: Annotated[
        str,
        Field(
            description="Jimvio QuantForg webhook URL.",
            validation_alias=AliasChoices(
                "JIMVIO_WEBHOOK_URL",
                "jimvio_webhook_url",
            ),
        ),
    ] = "https://www.jimvio.com/api/webhooks/quantforg"
    quantforg_webhook_secret: Annotated[
        SecretStr | None,
        Field(
            description=(
                "HMAC-SHA256 secret for X-QuantForg-Signature. "
                "Never log, print, or expose via API."
            ),
            validation_alias=AliasChoices(
                "QUANTFORG_WEBHOOK_SECRET",
                "JIMVIO_WEBHOOK_SECRET",
                "quantforg_webhook_secret",
            ),
        ),
    ] = None

    # -- RC1 Production Validation Pipeline ----------------------------------
    production_validation_mode: Annotated[
        bool,
        Field(
            description=(
                "Enable RC1 Production Validation Mode. AI / Quality / Confidence "
                "/ Risk / Portfolio / OMS build paths run normally; broker "
                "submission is governed by VALIDATION_EXECUTION_MODE. "
                "Never changes strategy, thresholds, or risk logic."
            ),
            validation_alias=AliasChoices(
                "PRODUCTION_VALIDATION_MODE",
                "production_validation_mode",
            ),
        ),
    ] = False
    validation_execution_mode: Annotated[
        str,
        Field(
            description=(
                "Broker execution under Production Validation Mode: "
                "paper (simulate fills, no MT5), shadow (build + record, no send), "
                "live (current production behavior)."
            ),
            validation_alias=AliasChoices(
                "VALIDATION_EXECUTION_MODE",
                "validation_execution_mode",
            ),
        ),
    ] = "paper"

    # -- Force First Trade (temporary live pipeline test; auto-disarms) ------
    force_first_trade: Annotated[
        bool,
        Field(
            description=(
                "Temporary test mode: waive Quality/Confluence/MTF gates for at "
                "most FORCE_FIRST_TRADE_MAX successful market orders, then "
                "auto-disarm. Never bypasses connectivity, margin, market open, "
                "or spread protection."
            ),
            validation_alias=AliasChoices("FORCE_FIRST_TRADE", "force_first_trade"),
        ),
    ] = False
    force_first_trade_max: Annotated[
        int,
        Field(
            ge=1,
            le=1,
            description="Hard cap on forced test trades (always 1).",
            validation_alias=AliasChoices(
                "FORCE_FIRST_TRADE_MAX", "force_first_trade_max"
            ),
        ),
    ] = 1
    force_first_trade_lot: Annotated[
        str,
        Field(
            description="Fixed lot size for forced test trade (default 0.01).",
            validation_alias=AliasChoices(
                "FORCE_FIRST_TRADE_LOT", "force_first_trade_lot"
            ),
        ),
    ] = "0.01"
    force_first_trade_direction: Annotated[
        str,
        Field(
            description="BUY | SELL | AUTO (H4 bias, else strategy direction).",
            validation_alias=AliasChoices(
                "FORCE_FIRST_TRADE_DIRECTION",
                "force_first_trade_direction",
            ),
        ),
    ] = "AUTO"

    # -- Risk lock override (TEST MODE: daily loss only; default off) --------
    allow_risk_lock_override: Annotated[
        bool,
        Field(
            description=(
                "TEST MODE only: allow Auto Trading to continue past the daily "
                "loss capital lock. Does not disable the Risk Engine. Never "
                "bypasses margin, broker validation, market closed, invalid "
                "volume/stops, or emergency stop. Default false in production."
            ),
            validation_alias=AliasChoices(
                "ALLOW_RISK_LOCK_OVERRIDE",
                "allow_risk_lock_override",
            ),
        ),
    ] = False

    # -- Multi-account dispatch (foundation only; LIVE fan-out stays off) ----
    multi_account_dispatch_enabled: Annotated[
        bool,
        Field(
            description=(
                "When true, allows durable multi-account signal dispatch records "
                "and eligibility evaluation. Does NOT authorize broker order_send "
                "fan-out. Default false — existing single-account LIVE path only."
            ),
            validation_alias=AliasChoices(
                "MULTI_ACCOUNT_DISPATCH_ENABLED",
                "multi_account_dispatch_enabled",
            ),
        ),
    ] = False
    multi_account_live_submit_enabled: Annotated[
        bool,
        Field(
            description=(
                "Owner-gated LIVE multi-account order submission. Requires "
                "MULTI_ACCOUNT_DISPATCH_ENABLED and explicit founder approval. "
                "Default false. Never enable from unit tests or CI."
            ),
            validation_alias=AliasChoices(
                "MULTI_ACCOUNT_LIVE_SUBMIT_ENABLED",
                "multi_account_live_submit_enabled",
            ),
        ),
    ] = False
    multi_account_oms_live_order_send_enabled: Annotated[
        bool,
        Field(
            description=(
                "Phase 12B explicit unlock for multi-account LIVE order_send on "
                "workers. Distinct from MULTI_ACCOUNT_LIVE_SUBMIT_ENABLED. "
                "Default false — LIVE path may authorize checks but must not "
                "submit real-money orders until Owner sets this true."
            ),
            validation_alias=AliasChoices(
                "MULTI_ACCOUNT_OMS_LIVE_ORDER_SEND_ENABLED",
                "multi_account_oms_live_order_send_enabled",
            ),
        ),
    ] = False
    qf_dispatch_lab_enabled: Annotated[
        bool,
        Field(
            description=(
                "Staging-only lab enqueue for durable dispatch demo proofs. "
                "Never authorizes LIVE submit. Default false. Forbidden in "
                "production app_env."
            ),
            validation_alias=AliasChoices(
                "QF_DISPATCH_LAB_ENABLED",
                "qf_dispatch_lab_enabled",
            ),
        ),
    ] = False
    worker_service_token: Annotated[
        SecretStr | None,
        Field(
            default=None,
            description=(
                "Shared bearer token for Windows MT5 worker agent → Railway "
                "control-plane APIs. Never log or expose. Rotate via Railway env."
            ),
            validation_alias=AliasChoices(
                "WORKER_SERVICE_TOKEN",
                "worker_service_token",
            ),
        ),
    ] = None
    worker_heartbeat_stale_seconds: Annotated[
        int,
        Field(
            ge=15,
            le=600,
            description="Seconds without heartbeat before a worker is stale",
            validation_alias=AliasChoices(
                "WORKER_HEARTBEAT_STALE_SECONDS",
                "worker_heartbeat_stale_seconds",
            ),
        ),
    ] = 45

    # -- Phase A institutional safety hardening (rollback = set False) -------
    phase_a_kill_persistence_enabled: Annotated[
        bool,
        Field(
            description=(
                "Phase A: restore durable kill/halt from ops state on restart. "
                "When false, in-memory kill remains; persisted state is retained."
            ),
            validation_alias=AliasChoices(
                "PHASE_A_KILL_PERSISTENCE_ENABLED",
                "phase_a_kill_persistence_enabled",
            ),
        ),
    ] = True
    phase_a_recon_gate_enabled: Annotated[
        bool,
        Field(
            description=(
                "Phase A: block NEW entries while UNKNOWN/RECONCILIATION_REQUIRED "
                "orders remain unresolved."
            ),
            validation_alias=AliasChoices(
                "PHASE_A_RECON_GATE_ENABLED",
                "phase_a_recon_gate_enabled",
            ),
        ),
    ] = True
    phase_a_md_firewall_enabled: Annotated[
        bool,
        Field(
            description=(
                "Phase A: enforce LIVE market-data freshness before new entries."
            ),
            validation_alias=AliasChoices(
                "PHASE_A_MD_FIREWALL_ENABLED",
                "phase_a_md_firewall_enabled",
            ),
        ),
    ] = True
    phase_a_burst_latch_enabled: Annotated[
        bool,
        Field(
            description=("Phase A: per-minute / reject-burst latch for new entries."),
            validation_alias=AliasChoices(
                "PHASE_A_BURST_LATCH_ENABLED",
                "phase_a_burst_latch_enabled",
            ),
        ),
    ] = True
    phase_a_control_vocab_enabled: Annotated[
        bool,
        Field(
            description="Phase A: ALLOW/REDUCE/BLOCK/HALT mapping layer.",
            validation_alias=AliasChoices(
                "PHASE_A_CONTROL_VOCAB_ENABLED",
                "phase_a_control_vocab_enabled",
            ),
        ),
    ] = True
    phase_a_decision_journal_enabled: Annotated[
        bool,
        Field(
            description="Phase A: decision audit journal for entry candidates.",
            validation_alias=AliasChoices(
                "PHASE_A_DECISION_JOURNAL_ENABLED",
                "phase_a_decision_journal_enabled",
            ),
        ),
    ] = True
    phase_a_max_tick_age_seconds: Annotated[
        float,
        Field(
            description=(
                "Phase A max quote age (seconds). Default matches "
                "StrategyRuntimeConfig.max_tick_age_seconds=120."
            ),
            validation_alias=AliasChoices(
                "PHASE_A_MAX_TICK_AGE_SECONDS",
                "phase_a_max_tick_age_seconds",
            ),
        ),
    ] = 120.0
    phase_a_degraded_tick_age_seconds: Annotated[
        float,
        Field(
            description="Phase A soft degraded quote age band (seconds).",
            validation_alias=AliasChoices(
                "PHASE_A_DEGRADED_TICK_AGE_SECONDS",
                "phase_a_degraded_tick_age_seconds",
            ),
        ),
    ] = 60.0
    phase_a_max_entries_per_minute: Annotated[
        int,
        Field(
            description="Phase A entry-burst latch threshold (per 60s).",
            validation_alias=AliasChoices(
                "PHASE_A_MAX_ENTRIES_PER_MINUTE",
                "phase_a_max_entries_per_minute",
            ),
        ),
    ] = 6
    phase_a_reject_burst_threshold: Annotated[
        int,
        Field(
            description="Phase A broker-reject burst threshold.",
            validation_alias=AliasChoices(
                "PHASE_A_REJECT_BURST_THRESHOLD",
                "phase_a_reject_burst_threshold",
            ),
        ),
    ] = 5
    phase_a_failure_burst_threshold: Annotated[
        int,
        Field(
            description="Phase A execution-failure burst threshold.",
            validation_alias=AliasChoices(
                "PHASE_A_FAILURE_BURST_THRESHOLD",
                "phase_a_failure_burst_threshold",
            ),
        ),
    ] = 5
    phase_a_ambiguous_burst_threshold: Annotated[
        int,
        Field(
            description="Phase A ambiguous-order burst threshold.",
            validation_alias=AliasChoices(
                "PHASE_A_AMBIGUOUS_BURST_THRESHOLD",
                "phase_a_ambiguous_burst_threshold",
            ),
        ),
    ] = 3
    phase_a_burst_cooldown_seconds: Annotated[
        float,
        Field(
            description="Phase A burst-latch cooldown seconds.",
            validation_alias=AliasChoices(
                "PHASE_A_BURST_COOLDOWN_SECONDS",
                "phase_a_burst_cooldown_seconds",
            ),
        ),
    ] = 300.0

    # -- Closed beta (server-side invite; never NEXT_PUBLIC) ------------------
    beta_mode: Annotated[
        bool,
        Field(
            description="Require invite unlock for closed beta UI gates.",
            validation_alias=AliasChoices("BETA_MODE", "beta_mode"),
        ),
    ] = False
    beta_invite_code: Annotated[
        str,
        Field(
            description=(
                "Server-only beta invite code. Never expose via NEXT_PUBLIC_*."
            ),
            validation_alias=AliasChoices("BETA_INVITE_CODE", "beta_invite_code"),
        ),
    ] = ""

    # -- Market Intelligence (optional licensed feeds) -----------------------
    news_intelligence_feed_url: Annotated[
        str,
        Field(
            description=(
                "Optional HTTPS JSON feed for financial news. "
                "Empty = no news items (never invents headlines)."
            ),
            validation_alias=AliasChoices(
                "NEWS_INTELLIGENCE_FEED_URL",
                "news_intelligence_feed_url",
            ),
        ),
    ] = ""
    economic_calendar_feed_url: Annotated[
        str,
        Field(
            description=(
                "Optional HTTPS JSON feed for economic calendar events. "
                "Empty = no calendar items (never invents events)."
            ),
            validation_alias=AliasChoices(
                "ECONOMIC_CALENDAR_FEED_URL",
                "economic_calendar_feed_url",
            ),
        ),
    ] = ""
    economic_calendar_countries: Annotated[
        str,
        Field(
            description=(
                "Comma-separated calendar country codes that can trigger a news "
                "blackout (e.g. 'USD'). Empty = every country in the feed."
            ),
            validation_alias=AliasChoices(
                "ECONOMIC_CALENDAR_COUNTRIES",
                "economic_calendar_countries",
            ),
        ),
    ] = ""

    # Official intelligence provider credentials (empty = disabled / unconfigured)
    finnhub_api_key: Annotated[
        str,
        Field(
            default="",
            validation_alias=AliasChoices("FINNHUB_API_KEY", "finnhub_api_key"),
            description="Finnhub API key for news/calendar/sentiment",
        ),
    ] = ""
    trading_economics_api_key: Annotated[
        str,
        Field(
            default="",
            validation_alias=AliasChoices(
                "TRADING_ECONOMICS_API_KEY",
                "trading_economics_api_key",
            ),
            description="Trading Economics API client key",
        ),
    ] = ""
    twelvedata_api_key: Annotated[
        str,
        Field(
            default="",
            validation_alias=AliasChoices("TWELVEDATA_API_KEY", "twelvedata_api_key"),
            description="Twelve Data API key",
        ),
    ] = ""
    alphavantage_api_key: Annotated[
        str,
        Field(
            default="",
            validation_alias=AliasChoices(
                "ALPHAVANTAGE_API_KEY",
                "alphavantage_api_key",
            ),
            description="Alpha Vantage API key",
        ),
    ] = ""
    polygon_api_key: Annotated[
        str,
        Field(
            default="",
            validation_alias=AliasChoices("POLYGON_API_KEY", "polygon_api_key"),
            description="Polygon.io API key",
        ),
    ] = ""
    binance_market_data_enabled: Annotated[
        bool,
        Field(
            default=True,
            validation_alias=AliasChoices(
                "BINANCE_MARKET_DATA_ENABLED",
                "binance_market_data_enabled",
            ),
            description="Enable Binance public market-data adapter",
        ),
    ] = True

    # -- Persistence ----------------------------------------------------------
    durable_persistence: Annotated[
        bool,
        Field(
            description=(
                "Use SQLAlchemy Postgres Unit of Work factories when not "
                "testing. Set False to force in-memory factories. "
                "Testing env always uses memory."
            )
        ),
    ] = True

    # -- Validators -----------------------------------------------------------

    @field_validator("allowed_hosts", "cors_origins", mode="before")
    @classmethod
    def _split_comma_separated(cls, value: Any) -> list[str]:
        """Accept comma-separated strings or native lists from the environment."""
        if value is None:
            return []
        if isinstance(value, str):
            items = [item.strip() for item in value.split(",") if item.strip()]
            # Empty ALLOWED_HOSTS="" must not become [] (rejects every Host).
            return items
        if isinstance(value, list):
            return value
        msg = f"Expected str or list, got {type(value).__name__}"
        raise TypeError(msg)

    @field_validator("credential_encryption_previous_keys", mode="before")
    @classmethod
    def _parse_previous_encryption_keys(cls, value: Any) -> list[Any]:
        if value is None or value == "":
            return []
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        if isinstance(value, list):
            return value
        msg = f"Expected str or list, got {type(value).__name__}"
        raise TypeError(msg)

    @field_validator("log_level")
    @classmethod
    def _normalize_log_level(cls, value: str) -> str:
        normalized = value.upper()
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if normalized not in allowed:
            msg = f"log_level must be one of {sorted(allowed)}, got '{value}'"
            raise ValueError(msg)
        return normalized

    @field_validator("log_format")
    @classmethod
    def _normalize_log_format(cls, value: str) -> str:
        normalized = value.lower()
        if normalized not in {"console", "json"}:
            msg = f"log_format must be 'console' or 'json', got '{value}'"
            raise ValueError(msg)
        return normalized

    @model_validator(mode="after")
    def _enforce_production_safety(self) -> Settings:
        """Harden production: coerce unsafe toggles; reject insecure secrets."""
        from urllib.parse import urlparse

        if self.app_env == AppEnvironment.PRODUCTION:
            # Platform dashboards often sync RELOAD=true / DEBUG=true from .env
            # templates. Coerce instead of crashing the container.
            if self.reload:
                object.__setattr__(self, "reload", False)
            if self.debug:
                object.__setattr__(self, "debug", False)
            # Production finalization — never allow temporary test overrides.
            if self.force_first_trade:
                object.__setattr__(self, "force_first_trade", False)
            if self.allow_risk_lock_override:
                object.__setattr__(self, "allow_risk_lock_override", False)
            if self.production_validation_mode:
                object.__setattr__(self, "production_validation_mode", False)
            # Public OpenAPI UI: opt-in only via DOCS_ENABLED=true (Dockerfile
            # defaults false). A 404 on /docs in production is intentional.
            docs_env = os.environ.get("DOCS_ENABLED", "").lower()
            object.__setattr__(
                self,
                "docs_enabled",
                docs_env in {"1", "true", "yes", "on"},
            )
            # Production universe: GOLD_ONLY is authoritative (XAUUSD only).
            # Explicit BROKER_DISCOVERED lifts the gold clamp for catalogue mode.
            # Invalid/empty values still fail closed.
            raw_mode = str(self.execution_universe_mode or "").strip().upper()
            raw_mode = raw_mode.replace("-", "_")
            if raw_mode == "GOLD_ONLY":
                object.__setattr__(self, "execution_universe_mode", "GOLD_ONLY")
                object.__setattr__(self, "gold_only_mode", True)
                object.__setattr__(self, "multi_symbol_enabled", False)
            elif raw_mode == "BROKER_DISCOVERED":
                object.__setattr__(self, "execution_universe_mode", "BROKER_DISCOVERED")
                object.__setattr__(self, "gold_only_mode", False)
                object.__setattr__(self, "multi_symbol_enabled", True)
            else:
                object.__setattr__(self, "execution_universe_mode", "FAIL_CLOSED")
                object.__setattr__(self, "gold_only_mode", False)
                object.__setattr__(self, "multi_symbol_enabled", False)
            # Live trading requires an explicit flag AND a configured live gateway
            # (URL + caller token). Without a token DI uses MockMT5Client and
            # cannot place real orders — keep settings.execution_enabled aligned.
            has_gateway = bool((self.mt5_gateway_base_url or "").strip())
            has_caller_token = bool((self.mt5_gateway_caller_token or "").strip())
            if self.execution_enabled and not (has_gateway and has_caller_token):
                object.__setattr__(self, "execution_enabled", False)
            insecure_markers = ("change-me", "dev_password", "secret-key-at-least")
            secret = self.secret_key.get_secret_value()
            if any(marker in secret for marker in insecure_markers):
                msg = "SECRET_KEY must be replaced with a strong production value"
                raise ValueError(msg)
            # Platforms often inject DATABASE_URL only; skip composed password check.
            dsn = (self.database_url_override or "").strip()
            if not dsn:
                password = self.postgres_password.get_secret_value()
                if any(marker in password for marker in insecure_markers):
                    msg = "POSTGRES_PASSWORD must be replaced in production"
                    raise ValueError(msg)

        domain = (self.railway_public_domain or "").strip()
        hosts = [h.strip() for h in self.allowed_hosts if h and h.strip()]

        # Production: never leave Host validation as a bare wildcard.
        railway_probe_hosts = (
            ".up.railway.app",
            "healthcheck.railway.app",
            "localhost",
            "127.0.0.1",
        )
        if self.app_env == AppEnvironment.PRODUCTION:
            hosts = [h for h in hosts if h != "*"]
            if domain and domain not in hosts:
                hosts = [domain, *hosts]
            if not hosts:
                hosts = [domain] if domain else []
                hosts.extend(railway_probe_hosts)
            else:
                for probe in railway_probe_hosts:
                    if probe not in hosts:
                        hosts.append(probe)
        else:
            # Empty or missing hosts reject every request behind Railway → edge 502.
            if not hosts:
                hosts = ["*"]
            if domain and "*" not in hosts and domain not in hosts:
                hosts = [*hosts, domain]

        if hosts != self.allowed_hosts:
            object.__setattr__(self, "allowed_hosts", hosts)

        # CORS: strip wildcards; production seeds Railway + canonical frontends.
        origins = [o.strip() for o in self.cors_origins if o and o.strip() and o != "*"]
        if self.app_env == AppEnvironment.PRODUCTION:
            from core.config.frontend_origins import (
                LOCAL_DEV_ORIGINS,
                PRODUCTION_FRONTEND_ORIGINS,
            )

            if domain:
                railway_origin = f"https://{domain}"
                if railway_origin not in origins:
                    origins.append(railway_origin)
            for frontend_origin in PRODUCTION_FRONTEND_ORIGINS:
                if frontend_origin not in origins:
                    origins.append(frontend_origin)
            # Local SPA → production API (e.g. next dev on :3000). Browser Origin
            # is unforgeable; only localhost / 127.0.0.1 are seeded.
            for local_origin in LOCAL_DEV_ORIGINS:
                if local_origin not in origins:
                    origins.append(local_origin)
            redirect = (self.auth_redirect_url or "").strip()
            if redirect:
                parsed = urlparse(redirect)
                if parsed.scheme in {"http", "https"} and parsed.netloc:
                    origin = f"{parsed.scheme}://{parsed.netloc}"
                    if origin not in origins:
                        origins.append(origin)
        if origins != self.cors_origins:
            object.__setattr__(self, "cors_origins", origins)

        return self

    # -- Computed properties --------------------------------------------------

    @property
    def is_development(self) -> bool:
        return self.app_env == AppEnvironment.DEVELOPMENT

    @property
    def is_production(self) -> bool:
        return self.app_env == AppEnvironment.PRODUCTION

    @property
    def is_testing(self) -> bool:
        return self.app_env == AppEnvironment.TESTING

    @property
    def database_url(self) -> str:
        """Async SQLAlchemy connection URL (asyncpg driver), query-cleaned."""
        return self._asyncpg_dsn_and_ssl()[0]

    def _asyncpg_dsn_and_ssl(self) -> tuple[str, bool]:
        """Normalize DSN for asyncpg and decide whether TLS is required."""
        from urllib.parse import quote

        override = (self.database_url_override or "").strip()
        if not override and self.supabase_db_password is not None:
            password = self.supabase_db_password.get_secret_value().strip()
            ref = self._supabase_project_ref
            if password and ref:
                override = (
                    f"postgresql://postgres.{ref}:{quote(password, safe='')}"
                    f"@aws-1-eu-west-1.pooler.supabase.com:5432/postgres"
                )
        if override:
            raw = self._as_asyncpg_url(override)
        else:
            password = self.postgres_password.get_secret_value()
            raw = (
                f"postgresql+asyncpg://{self.postgres_user}:{password}"
                f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
            )
        return self._strip_libpq_ssl_params(raw)

    @property
    def _supabase_project_ref(self) -> str | None:
        """Extract project ref from ``SUPABASE_URL`` when present."""
        from urllib.parse import urlparse

        raw = (self.supabase_url or "").strip()
        if not raw:
            return None
        host = (urlparse(raw).hostname or "").lower()
        # <ref>.supabase.co
        if host.endswith(".supabase.co"):
            return host.split(".", 1)[0] or None
        return None

    def _strip_libpq_ssl_params(self, url: str) -> tuple[str, bool]:
        """Remove libpq-only query params; return (clean_url, use_ssl)."""
        from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

        parsed = urlparse(url)
        query = dict(parse_qsl(parsed.query, keep_blank_values=True))
        sslmode = (query.pop("sslmode", "") or "").lower()
        query.pop("channel_binding", None)
        query.pop("sslrootcert", None)
        query.pop("sslcert", None)
        query.pop("sslkey", None)

        host = (parsed.hostname or "").lower()
        supabase_host = "supabase.co" in host or "supabase.com" in host
        private_host = host.endswith(".railway.internal") or host in {
            "localhost",
            "127.0.0.1",
        }

        if self.postgres_ssl is True:
            use_ssl = True
        elif self.postgres_ssl is False:
            use_ssl = False
        elif sslmode in {"require", "verify-ca", "verify-full"}:
            use_ssl = True
        elif sslmode in {"disable", "allow", "prefer"}:
            use_ssl = False
        else:
            # Supabase public/pooler endpoints expect TLS (often with a
            # non-standard chain). Private Railway hosts stay cleartext.
            use_ssl = supabase_host and not private_host

        cleaned = urlunparse(
            (
                parsed.scheme,
                parsed.netloc,
                parsed.path,
                parsed.params,
                urlencode(query),
                parsed.fragment,
            )
        )
        return cleaned, use_ssl

    @property
    def asyncpg_connect_args(self) -> dict[str, Any]:
        """Connect args for ``create_async_engine`` (SSL + pooler-safe cache)."""
        import ssl
        from urllib.parse import urlparse

        url, use_ssl = self._asyncpg_dsn_and_ssl()
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        port = parsed.port or 5432
        args: dict[str, Any] = {}

        # PgBouncer (Supabase pooler / transaction mode) rejects prepared
        # statements — disable asyncpg's statement cache for those targets.
        if port == 6543 or "pooler.supabase.com" in host:
            args["statement_cache_size"] = 0

        # Fail fast on Railway — never hang healthchecks on unreachable DB.
        args.setdefault("timeout", 10)

        if not use_ssl:
            return args

        # Supabase pooler presents a chain that fails default CA verification
        # on many runtimes; encrypt the socket without hostname CA pin.
        if "supabase.co" in host or "supabase.com" in host:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            args["ssl"] = ctx
        else:
            args["ssl"] = True
        return args

    @staticmethod
    def _as_asyncpg_url(url: str) -> str:
        """Normalize platform DSNs to SQLAlchemy asyncpg form."""
        if url.startswith("postgresql+asyncpg://"):
            return url
        if url.startswith("postgres://"):
            return "postgresql+asyncpg://" + url.removeprefix("postgres://")
        if url.startswith("postgresql://"):
            return "postgresql+asyncpg://" + url.removeprefix("postgresql://")
        return url

    @property
    def redis_configured(self) -> bool:
        """True when Redis was explicitly provisioned via ``REDIS_URL``."""
        return bool((self.redis_url_override or "").strip())

    @property
    def redis_url(self) -> str:
        """Redis connection URL."""
        override = (self.redis_url_override or "").strip()
        if override:
            return override
        scheme = "rediss" if self.redis_ssl else "redis"
        auth = ""
        if self.redis_password is not None:
            secret = self.redis_password.get_secret_value()
            if secret:
                auth = f":{secret}@"
        return f"{scheme}://{auth}{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @property
    def supabase_configured(self) -> bool:
        """Return True when URL and at least one API key are present."""
        return bool(self.supabase_url.strip()) and self.supabase_api_key is not None

    @property
    def supabase_api_key(self) -> str | None:
        """Prefer publishable key; fall back to legacy anon JWT."""
        if self.supabase_publishable_key is not None:
            value = self.supabase_publishable_key.get_secret_value().strip()
            if value:
                return value
        if self.supabase_anon_key is not None:
            value = self.supabase_anon_key.get_secret_value().strip()
            if value:
                return value
        return None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide cached settings singleton.

    Call ``get_settings.cache_clear()`` in tests to reload configuration.
    """
    return Settings()
