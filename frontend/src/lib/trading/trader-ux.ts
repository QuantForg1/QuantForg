/** Trader UX helpers — session-driven labels. Never invent LIVE_BROKER. */

export const LIVE_BROKER = "LIVE_BROKER";

export type ConnectionDisplayState =
  | "CONNECTED"
  | "CONNECTING"
  | "DISCONNECTED"
  | "BROKER_NOT_CONNECTED"
  | "ACCOUNT_SESSION_MISMATCH"
  | "OWNERSHIP_UNVERIFIED"
  | "DATA_UNAVAILABLE"
  | "CATALOGUE_UNAVAILABLE"
  | "EMPTY";

export type ConnectionPresentation = {
  state: ConnectionDisplayState;
  label: string;
  tone: "success" | "warning" | "danger" | "neutral";
  health: string;
  maskedLogin: string;
  server: string;
  lastVerified: string | null;
  connected: boolean;
  ownership: "owned" | "none";
  catalogueUnavailable: boolean;
  accountUnavailable: boolean;
  liveBrokerCatalogue: boolean;
};

const TRADER_ERROR_COPY: Record<string, string> = {
  BROKER_NOT_CONNECTED: "Connect your broker account to start.",
  not_connected: "Connect your broker account to start.",
  INVALID_CREDENTIALS: "Broker login or password was not accepted.",
  CONNECTION_FAILED: "Could not verify the broker connection.",
  GATEWAY_UNAVAILABLE:
    "Broker gateway unreachable. Account link may still be saved — open Broker Accounts to reconnect for live sync. Public market charts still use the platform feed when available.",
  gateway_unavailable:
    "Broker gateway unreachable. Account link may still be saved — open Broker Accounts to reconnect for live sync. Public market charts still use the platform feed when available.",
  CLOUDFLARE_ORIGIN_UNREACHABLE:
    "Broker gateway path is unreachable. Account link may still be saved — open Broker Accounts to reconnect for live sync. Public market charts are separate from this path.",
  cloudflare_origin_unreachable:
    "Broker gateway path is unreachable. Account link may still be saved — open Broker Accounts to reconnect for live sync. Public market charts are separate from this path.",
  ACCOUNT_SESSION_MISMATCH: "Your trading session needs to be reconnected.",
  account_session_mismatch: "Your trading session needs to be reconnected.",
  CATALOGUE_UNAVAILABLE: "Connect or verify your broker and refresh market data.",
  OPEN_EXPOSURE:
    "This account has open positions or pending orders. They stay at the broker and are not closed. Confirm the switch to leave them without management from this terminal.",
  EXPOSURE_UNVERIFIED:
    "Open positions could not be read, so the account was not switched.",
  ACCOUNT_MODE_MISMATCH:
    "This is a LIVE (real money) account. Choose Live instead of Demo, then connect again.",
  OWNERSHIP_HELD:
    "This attached account is owned by another user. Enter the account password to claim it. A gateway that is online does not grant ownership.",
};

const OWNERSHIP_REASON_COPY: Record<string, string> = {
  login_owned_by_other_user: TRADER_ERROR_COPY.OWNERSHIP_HELD,
  role_not_privileged:
    "This sign-in cannot claim the attached terminal. Use the account password.",
  bind_timeout:
    "Ownership verification did not finish. Refresh and use Connect MT5 Account again.",
  bind_failed:
    "Ownership verification failed. Refresh and use Connect MT5 Account again.",
  gateway_handle_unavailable:
    "The gateway is online, but the terminal session is not ready to claim.",
  unresolved_live_identity:
    "The terminal did not report a verified account. Connect with login and password.",
  bind_user_session_failed:
    "The terminal identity could not be saved to your account. Use Connect MT5 Account again.",
  claim_failed:
    "Ownership was not verified. A gateway that is online does not grant ownership.",
};

export function ownershipBlockMessage(reason: unknown): string {
  const key = String(reason || "").trim();
  return OWNERSHIP_REASON_COPY[key] || "";
}

export function isLiveBrokerCatalogue(session: Record<string, unknown>): boolean {
  return (
    session.catalogue_source === LIVE_BROKER &&
    session.catalogue_unavailable !== true
  );
}

export function sessionOwnership(
  session: Record<string, unknown>,
): "owned" | "none" {
  const raw = String(session.ownership || "").trim().toLowerCase();
  if (raw === "owned" || session.owned === true) return "owned";
  return "none";
}

/** Authoritative layered connection model from /trading/session. */
export type BrokerConnectionLayers = {
  linked: boolean;
  workerAssigned: boolean | null;
  terminalStarted: boolean;
  authenticated: boolean;
  marketData: boolean;
  synced: boolean;
  dispatchReady: boolean;
  tradingPermitted: boolean;
  notReadyReasons: string[];
  path: string;
  summary: "offline" | "linked" | "authenticated" | "trading_permitted" | string;
};

const LAYER_REASON_COPY: Record<string, string> = {
  account_not_linked: "Account not linked.",
  account_session_mismatch: "Trading session needs reconnect.",
  terminal_not_attached: "Terminal startup failed or not attached.",
  credentials_not_verified: "Credentials not verified.",
  broker_not_authenticated: "Broker authentication incomplete.",
  market_data_unavailable: "Market data unavailable.",
  account_sync_stale: "Account synchronization incomplete.",
  trading_permission_disabled: "Trading permission disabled.",
  worker_offline: "Worker offline.",
  invalid_login: "Invalid login.",
  invalid_password: "Invalid password.",
  incorrect_server: "Incorrect server.",
  broker_server_unavailable: "Broker server unavailable.",
  authentication_timeout: "Authentication timeout.",
  account_revoked: "Account revoked.",
};

export function connectionLayerReasonMessage(reason: unknown): string {
  const key = String(reason || "").trim();
  return LAYER_REASON_COPY[key] || "";
}

export function resolveBrokerConnectionLayers(
  session: Record<string, unknown>,
): BrokerConnectionLayers {
  const raw =
    session.connection_layers && typeof session.connection_layers === "object"
      ? (session.connection_layers as Record<string, unknown>)
      : null;
  if (raw) {
    const reasons = Array.isArray(raw.not_ready_reasons)
      ? raw.not_ready_reasons.map((r) => String(r))
      : [];
    return {
      linked: Boolean(raw.linked),
      workerAssigned:
        raw.worker_assigned == null ? null : Boolean(raw.worker_assigned),
      terminalStarted: Boolean(raw.terminal_started),
      authenticated: Boolean(raw.authenticated),
      marketData: Boolean(raw.market_data),
      synced: Boolean(raw.synced),
      dispatchReady: Boolean(raw.dispatch_ready),
      tradingPermitted: Boolean(raw.trading_permitted),
      notReadyReasons: reasons,
      path: String(raw.path || "unknown"),
      summary: String(raw.summary || "offline"),
    };
  }
  // Fallback when older payloads lack connection_layers.
  const owned = sessionOwnership(session) === "owned";
  const brokerConnected = String(session.broker || "") === "Connected";
  const authenticated = Boolean(
    owned &&
      brokerConnected &&
      (session.broker_authenticated === true || session.balance != null),
  );
  const terminalStarted =
    String(session.mt5_terminal || "").toLowerCase() === "connected";
  const marketData =
    owned &&
    session.catalogue_unavailable !== true &&
    String(session.catalogue_source || "") !== "" &&
    String(session.catalogue_source || "") !== "UNAVAILABLE";
  const synced =
    owned &&
    Boolean(session.last_verified) &&
    ["Healthy", "CONNECTED", "RUNNING"].includes(
      String(session.connection || ""),
    );
  const tradingPermitted =
    session.orders_may_submit === true ||
    String(session.trading_authorization || "").toLowerCase() === "enabled";
  const reasons: string[] = [];
  if (!owned) reasons.push("account_not_linked");
  if (owned && !terminalStarted) reasons.push("terminal_not_attached");
  if (owned && !authenticated) reasons.push("credentials_not_verified");
  if (owned && !marketData) reasons.push("market_data_unavailable");
  if (owned && !synced) reasons.push("account_sync_stale");
  if (owned && !tradingPermitted) reasons.push("trading_permission_disabled");
  return {
    linked: owned,
    workerAssigned: null,
    terminalStarted,
    authenticated,
    marketData,
    synced,
    dispatchReady: false,
    tradingPermitted,
    notReadyReasons: reasons,
    path: "legacy_fallback",
    summary: tradingPermitted
      ? "trading_permitted"
      : authenticated
        ? "authenticated"
        : owned
          ? "linked"
          : "offline",
  };
}

export function resolveConnectionPresentation(
  session: Record<string, unknown>,
  opts?: { connecting?: boolean },
): ConnectionPresentation {
  const layers = resolveBrokerConnectionLayers(session);
  const ux = String(session.ux_state || "");
  const broker = String(session.broker || "");
  // Authoritative: authenticated layer beats legacy broker label alone.
  const connected =
    layers.authenticated ||
    (broker === "Connected" && layers.linked && layers.summary !== "offline");
  const mismatch =
    ux === "SESSION_MISMATCH" ||
    String(session.session_code || "") === "ACCOUNT_SESSION_MISMATCH" ||
    layers.notReadyReasons.includes("account_session_mismatch");
  const catalogueUnavailable =
    Boolean(session.catalogue_unavailable) ||
    ux === "CATALOGUE_UNAVAILABLE" ||
    (layers.linked && !layers.marketData);
  const accountUnavailable =
    Boolean(session.account_unavailable) ||
    (layers.linked && !layers.synced);
  const maskedLogin = String(session.account || "—") || "—";
  const server = String(session.server || "—") || "—";
  const lastVerified =
    typeof session.last_verified === "string" && session.last_verified
      ? session.last_verified
      : null;
  const healthRaw = String(session.connection || "");
  const health = mismatch
    ? "Degraded"
    : layers.synced
      ? healthRaw || "Healthy"
      : layers.authenticated
        ? healthRaw || "Degraded"
        : healthRaw || (connected ? "Healthy" : "Disconnected");
  const ownership = sessionOwnership(session);

  if (!ux && !broker && !opts?.connecting) {
    return {
      state: "DISCONNECTED",
      label: "…",
      tone: "neutral",
      health: "—",
      maskedLogin: "—",
      server: "—",
      lastVerified: null,
      connected: false,
      ownership: "none",
      catalogueUnavailable: true,
      accountUnavailable: true,
      liveBrokerCatalogue: false,
    };
  }

  if (opts?.connecting) {
    return {
      state: "CONNECTING",
      label: "CONNECTING",
      tone: "warning",
      health: "Connecting",
      maskedLogin,
      server,
      lastVerified,
      connected: false,
      ownership: "none",
      catalogueUnavailable: true,
      accountUnavailable: true,
      liveBrokerCatalogue: false,
    };
  }
  if (mismatch) {
    return {
      state: "ACCOUNT_SESSION_MISMATCH",
      label: "ACCOUNT_SESSION_MISMATCH",
      tone: "danger",
      health: "Degraded",
      maskedLogin,
      server,
      lastVerified,
      connected: false,
      ownership: "none",
      catalogueUnavailable: true,
      accountUnavailable: true,
      liveBrokerCatalogue: false,
    };
  }
  // Gateway may report Connected while ownership is unverified — do not
  // collapse that into BROKER_NOT_CONNECTED.
  if (ownership !== "owned" && broker === "Connected" && ux !== "NO_BROKER") {
    return {
      state: "OWNERSHIP_UNVERIFIED",
      label: "NOT OWNED",
      tone: "danger",
      health: "Degraded",
      maskedLogin,
      server,
      lastVerified,
      connected: false,
      ownership,
      catalogueUnavailable: true,
      accountUnavailable: true,
      liveBrokerCatalogue: false,
    };
  }
  if (!connected || ux === "NO_BROKER") {
    return {
      state: "BROKER_NOT_CONNECTED",
      label: "BROKER NOT CONNECTED",
      tone: "danger",
      health: "Disconnected",
      maskedLogin: "—",
      server: server === "—" ? "—" : server,
      lastVerified,
      connected: false,
      ownership: "none",
      catalogueUnavailable: true,
      accountUnavailable: true,
      liveBrokerCatalogue: false,
    };
  }
  if (ownership !== "owned") {
    return {
      state: "OWNERSHIP_UNVERIFIED",
      label: "NOT OWNED",
      tone: "danger",
      health: "Degraded",
      maskedLogin,
      server,
      lastVerified,
      connected: false,
      ownership,
      catalogueUnavailable: true,
      accountUnavailable: true,
      liveBrokerCatalogue: false,
    };
  }
  if (catalogueUnavailable) {
    return {
      state: "CATALOGUE_UNAVAILABLE",
      label: "CONNECTED",
      tone: "warning",
      health,
      maskedLogin,
      server,
      lastVerified,
      connected: true,
      ownership,
      catalogueUnavailable: true,
      accountUnavailable,
      liveBrokerCatalogue: false,
    };
  }
  return {
    state: "CONNECTED",
    label: "CONNECTED",
    tone: "success",
    health: health || "Healthy",
    maskedLogin,
    server,
    lastVerified,
    connected: true,
    ownership,
    catalogueUnavailable: false,
    accountUnavailable,
    liveBrokerCatalogue: isLiveBrokerCatalogue(session),
  };
}

export function traderFacingErrorMessage(error: {
  code?: string;
  message?: string;
  details?: unknown;
}): string {
  const details =
    error.details && typeof error.details === "object"
      ? (error.details as Record<string, unknown>)
      : {};
  const reason = String(details.reason || "");
  const code = String(error.code || reason || "");
  if (TRADER_ERROR_COPY[code]) return TRADER_ERROR_COPY[code];
  const upper = code.toUpperCase();
  if (TRADER_ERROR_COPY[upper]) return TRADER_ERROR_COPY[upper];
  const msg = String(error.message || "");
  const hay = `${msg} ${reason} ${code}`.toLowerCase();
  if (
    hay.includes("cloudflare_origin_unreachable") ||
    hay.includes("origin unreachable") ||
    /\b530\b/.test(hay) ||
    hay.includes("error code: 1033")
  ) {
    return TRADER_ERROR_COPY.CLOUDFLARE_ORIGIN_UNREACHABLE;
  }
  for (const key of Object.keys(TRADER_ERROR_COPY)) {
    if (msg.includes(key) || reason === key) return TRADER_ERROR_COPY[key];
  }
  if (
    /gateway|unreachable|timed out|timeout|connection refused|connection reset/i.test(
      msg,
    )
  ) {
    return TRADER_ERROR_COPY.GATEWAY_UNAVAILABLE;
  }
  if (/traceback|exception|stack|password|token|secret/i.test(msg)) {
    return TRADER_ERROR_COPY.CONNECTION_FAILED;
  }
  return msg || TRADER_ERROR_COPY.CONNECTION_FAILED;
}

export function scoreDisplay(value: unknown): string {
  if (value == null || value === "" || value === "UNKNOWN" || value === "—") {
    return "UNKNOWN";
  }
  if (typeof value === "number" && Number.isFinite(value)) return String(value);
  if (typeof value === "string" && value.trim() !== "") {
    const n = Number(value);
    if (Number.isFinite(n) && value.trim() === String(n)) return String(n);
    if (value.toUpperCase() === "UNKNOWN") return "UNKNOWN";
    return value;
  }
  return "UNKNOWN";
}

export function isValidBrokerSymbol(raw: unknown): boolean {
  const s = String(raw ?? "").trim();
  if (!s) return false;
  const upper = s.toUpperCase();
  if (upper === "UNKNOWN" || upper === "NULL" || upper === "NONE" || s === "—") {
    return false;
  }
  if (s.length > 64) return false;
  return /^[A-Za-z0-9][A-Za-z0-9._/#-]*$/.test(s);
}

export function mergeCatalogueRows(
  instruments: Record<string, unknown>[],
  opportunityRows: Record<string, unknown>[],
): Record<string, unknown>[] {
  const byKey = new Map<string, Record<string, unknown>>();
  for (const row of opportunityRows) {
    const raw = row.broker_symbol || row.symbol || row.canonical_symbol || "";
    if (!isValidBrokerSymbol(raw)) continue;
    const key = String(raw).trim().toUpperCase();
    byKey.set(key, row);
  }
  if (instruments.length === 0) return [];
  const out: Record<string, unknown>[] = [];
  for (const inst of instruments) {
    const raw = inst.broker_symbol || inst.canonical_symbol || inst.symbol || "";
    if (!isValidBrokerSymbol(raw)) continue;
    const key = String(raw).trim().toUpperCase();
    const scored = byKey.get(key);
    out.push(
      scored
        ? { ...inst, ...scored, has_research_signal: true }
        : { ...inst, has_research_signal: false },
    );
  }
  return out;
}

export function skippedMalformedInstrumentCount(
  instruments: Record<string, unknown>[],
): number {
  return instruments.filter((inst) => {
    const raw = inst.broker_symbol || inst.canonical_symbol || inst.symbol || "";
    return !isValidBrokerSymbol(raw);
  }).length;
}

export function hasResearchSignal(row: Record<string, unknown>): boolean {
  if (row.has_research_signal === true) return true;
  if (row.has_research_signal === false) return false;
  const dir = String(row.direction || "")
    .trim()
    .toUpperCase();
  const scored =
    numericSortValue(row.research_rank_score) != null ||
    numericSortValue(row.opportunity_score) != null ||
    row.qualified_research === true;
  if (dir === "BUY" || dir === "SELL") {
    if (scored) return true;
    const status = String(row.board_status || "").trim().toUpperCase();
    return status === "QUALIFIED" || status === "ANALYZED" || status === "ACTIVE";
  }
  // Explicit WAIT / NEUTRAL research rows with a real score remain visible.
  if (dir === "WAIT" || dir === "NEUTRAL") {
    const status = String(row.board_status || "").trim().toUpperCase();
    if (status === "DISCOVERED" || status === "DATA_READY") return false;
    if (numericSortValue(row.research_rank_score) != null) return true;
    if (row.qualified_research === true) return true;
    const opp = numericSortValue(row.opportunity_score);
    return opp != null && opp > 0;
  }
  return false;
}

export const MARKET_PAGE_SIZE = 50;

export function cataloguePageSlice<T>(
  rows: T[],
  page: number,
  pageSize = MARKET_PAGE_SIZE,
): T[] {
  if (rows.length === 0) return [];
  const pageCount = Math.max(1, Math.ceil(rows.length / pageSize));
  const pageSafe = Math.min(Math.max(1, page), pageCount);
  return rows.slice((pageSafe - 1) * pageSize, pageSafe * pageSize);
}

export function marketDataState(row: Record<string, unknown>): string {
  const dq =
    row.data_quality && typeof row.data_quality === "object"
      ? (row.data_quality as Record<string, unknown>)
      : {};
  const raw = String(
    dq.state || row.data_state || row.status || row.market_status || "UNKNOWN",
  )
    .trim()
    .toUpperCase();
  const allowed = new Set([
    "LIVE",
    "STALE",
    "NO_DATA",
    "MARKET_CLOSED",
    "DISABLED",
    "INSUFFICIENT_HISTORY",
    "UNSUPPORTED",
    "ERROR",
    "UNKNOWN",
    "CATALOGUE_UNAVAILABLE",
  ]);
  return allowed.has(raw) ? raw : "UNKNOWN";
}

export const ASSET_CLASS_ORDER = [
  "FOREX",
  "METALS",
  "CRYPTO",
  "INDICES",
  "ENERGY",
  "STOCKS",
  "COMMODITIES",
  "OTHER",
] as const;

export type CatalogueViewState =
  | "NOT_READY"
  | "UNAVAILABLE"
  | "LIVE_EMPTY"
  | "LIVE_ROWS";

export type RobotDisplayState =
  | "READY"
  | "RUNNING"
  | "PAUSED"
  | "STOPPED"
  | "BLOCKED";

export type MarketFilterState = {
  q: string;
  assetClass: string;
  session: string;
  regime: string;
  status: string;
  freshness: string;
  direction: string;
};

export const EMPTY_MARKET_FILTERS: MarketFilterState = {
  q: "",
  assetClass: "ALL",
  session: "ALL",
  regime: "ALL",
  status: "ALL",
  freshness: "ALL",
  direction: "ALL",
};

/** Unavailable / missing numerics render as em dash — never coerced to 0. */
export function numericDisplay(value: unknown): string {
  if (value == null || value === "" || value === "—" || value === "UNKNOWN") {
    return "—";
  }
  if (typeof value === "number") {
    return Number.isFinite(value) ? String(value) : "—";
  }
  if (typeof value === "string" && value.trim() !== "") {
    const n = Number(value);
    if (Number.isFinite(n) && value.trim() === String(n)) return String(n);
    if (value.toUpperCase() === "UNKNOWN") return "—";
    return value;
  }
  return "—";
}

export function priceDisplay(value: unknown, digits = 5): string {
  if (value == null || value === "" || value === "—") return "—";
  const n = typeof value === "number" ? value : Number(value);
  if (!Number.isFinite(n)) return "—";
  return n.toFixed(Math.min(Math.max(digits, 2), 8));
}

export function normalizeAssetClass(raw: unknown): string {
  const v = String(raw ?? "")
    .trim()
    .toUpperCase();
  if (!v || v === "—" || v === "NULL") return "UNKNOWN";
  if (["FOREX", "FX", "CURRENCY", "CURRENCIES"].includes(v)) return "FOREX";
  if (["CRYPTO", "CRYPTOCURRENCY", "CRYPTOCURRENCIES"].includes(v)) return "CRYPTO";
  if (["METALS", "METAL"].includes(v)) return "METALS";
  if (["INDICES", "INDEX"].includes(v)) return "INDICES";
  if (["ENERGY", "ENERGIES"].includes(v)) return "ENERGY";
  if (["COMMODITY", "COMMODITIES"].includes(v)) return "COMMODITIES";
  if (["STOCK", "STOCKS", "EQUITY", "EQUITIES", "SHARES"].includes(v)) return "STOCKS";
  if (v === "OTHER") return "OTHER";
  if (v === "UNKNOWN") return "UNKNOWN";
  return v;
}

export function presentAssetClasses(rows: Record<string, unknown>[]): string[] {
  const seen = new Set<string>();
  for (const row of rows) {
    const cls = normalizeAssetClass(row.asset_class);
    if (cls) seen.add(cls);
  }
  const ordered = ASSET_CLASS_ORDER.filter((cls) => seen.has(cls));
  const extra = [...seen]
    .filter((cls) => !ASSET_CLASS_ORDER.includes(cls as (typeof ASSET_CLASS_ORDER)[number]) && cls !== "UNKNOWN")
    .sort();
  const unknown = seen.has("UNKNOWN") ? ["UNKNOWN"] : [];
  return [...ordered, ...extra, ...unknown];
}

export function uniqueRowValues(
  rows: Record<string, unknown>[],
  pick: (row: Record<string, unknown>) => string,
): string[] {
  const seen = new Set<string>();
  for (const row of rows) {
    const v = pick(row).trim();
    if (v && v !== "—" && v !== "UNKNOWN") seen.add(v);
  }
  return [...seen].sort();
}

export function rowRegime(row: Record<string, unknown>): string {
  const evidence =
    row.evidence && typeof row.evidence === "object"
      ? (row.evidence as Record<string, unknown>)
      : {};
  return String(evidence.REGIME || row.regime || row.market_regime || "UNKNOWN")
    .trim()
    .toUpperCase() || "UNKNOWN";
}

export function rowSession(row: Record<string, unknown>): string {
  return String(row.session || row.trading_session || "UNKNOWN")
    .trim()
    .toUpperCase() || "UNKNOWN";
}

export function rowDirection(row: Record<string, unknown>): string {
  const dir = String(row.direction || "UNKNOWN").trim().toUpperCase();
  if (dir.includes("BUY")) return "BUY";
  if (dir.includes("SELL")) return "SELL";
  if (dir === "WAIT") return "WAIT";
  return dir || "UNKNOWN";
}

export function instrumentSymbol(row: Record<string, unknown>): string {
  return String(
    row.broker_symbol || row.symbol || row.canonical_symbol || row.code || "",
  ).trim();
}

export function instrumentName(row: Record<string, unknown>): string {
  const name = String(row.description || row.name || row.display_name || "").trim();
  return name || instrumentSymbol(row) || "—";
}

export function catalogueViewState(input: {
  connected: boolean;
  mismatch: boolean;
  liveBrokerSession: boolean;
  catalogueUnavailable: boolean;
  snapshotFetched: boolean;
  snapshotError: boolean;
  catalogueSource?: unknown;
  instrumentCount: number;
}): CatalogueViewState {
  if (input.mismatch || !input.connected) return "UNAVAILABLE";
  if (input.catalogueUnavailable || !input.liveBrokerSession) return "UNAVAILABLE";
  if (input.snapshotError) return "UNAVAILABLE";
  if (!input.snapshotFetched) return "NOT_READY";
  const source = String(input.catalogueSource || "").trim().toUpperCase();
  if (source !== LIVE_BROKER) return "UNAVAILABLE";
  return input.instrumentCount === 0 ? "LIVE_EMPTY" : "LIVE_ROWS";
}

/** Global research catalogue — independent of the viewer's personal MT5 session. */
export function researchUniverseViewState(input: {
  snapshotFetched: boolean;
  snapshotError: boolean;
  catalogueSource?: unknown;
  instrumentCount: number;
}): CatalogueViewState {
  if (input.snapshotError) return "UNAVAILABLE";
  if (!input.snapshotFetched) return "NOT_READY";
  const source = String(input.catalogueSource || "").trim().toUpperCase();
  if (source !== LIVE_BROKER) return "UNAVAILABLE";
  return input.instrumentCount === 0 ? "LIVE_EMPTY" : "LIVE_ROWS";
}

export type LiveAuthorizationState =
  | "LIVE_DISABLED"
  | "LIVE_PAUSED"
  | "LIVE_ENABLED"
  | "EXECUTION_BLOCKED";

export type ResearchDeskLiveTradingState =
  | "LIVE_TRADING_UNAVAILABLE"
  | "LIVE_TRADING_DISABLED"
  | "LIVE_TRADING_ENABLED"
  | "LIVE_TRADING_PAUSED"
  | "LIVE_TRADING_BLOCKED";

function liveStateFromSession(live?: {
  liveTradingState?: unknown;
  ordersMaySubmit?: unknown;
  liveAuthorization?: unknown;
}): LiveAuthorizationState | null {
  const auth = String(live?.liveAuthorization || "")
    .trim()
    .toUpperCase();
  if (
    auth === "LIVE_ENABLED" ||
    auth === "LIVE_PAUSED" ||
    auth === "LIVE_DISABLED" ||
    auth === "EXECUTION_BLOCKED"
  ) {
    return auth;
  }
  const state = String(live?.liveTradingState || "")
    .trim()
    .toUpperCase();
  if (state === "ENABLED" || state === "LIVE_ENABLED") return "LIVE_ENABLED";
  if (state === "PAUSED") return "LIVE_PAUSED";
  if (live?.ordersMaySubmit === true) return "LIVE_ENABLED";
  if (live?.ordersMaySubmit === false && (state === "ENABLED" || state === "LIVE_ENABLED")) {
    return "EXECUTION_BLOCKED";
  }
  if (state === "DISABLED" || state === "ARMED" || state === "KILLED") {
    return "LIVE_DISABLED";
  }
  return null;
}

/** Live authorization comes from the backend controller, never from broker connection. */
export function researchDeskLiveTradingStatus(
  connection: {
    connected: boolean;
    state: string;
  },
  trading?: unknown,
  live?: {
    liveTradingState?: unknown;
    ordersMaySubmit?: unknown;
    liveAuthorization?: unknown;
  },
): {
  label: string;
  detail: string;
  state: ResearchDeskLiveTradingState;
} {
  const auth = liveStateFromSession(live);
  if (auth === "LIVE_ENABLED") {
    return {
      label: "LIVE_ENABLED",
      detail:
        "Existing Weltrade single-account LIVE controller permits order evaluation. This is not multi-account LIVE dispatch.",
      state: "LIVE_TRADING_ENABLED",
    };
  }
  if (auth === "LIVE_PAUSED") {
    return {
      label: "LIVE_PAUSED",
      detail:
        "Live trading is paused. Gold research still needs a reachable broker connection.",
      state: "LIVE_TRADING_PAUSED",
    };
  }
  if (auth === "EXECUTION_BLOCKED") {
    return {
      label: "EXECUTION_BLOCKED",
      detail: "Live trading is authorized but a safety gate is blocking new orders.",
      state: "LIVE_TRADING_BLOCKED",
    };
  }
  const legacyAuthorized =
    connection.connected &&
    (trading === "Enabled" || trading === true || trading === "AUTHORIZED");
  if (legacyAuthorized && auth == null) {
    return {
      label: "LIVE_ENABLED",
      detail:
        "Existing Weltrade single-account authorization and risk controls currently permit execution. Multi-account LIVE dispatch remains separate and disabled unless explicitly gated on.",
      state: "LIVE_TRADING_ENABLED",
    };
  }
  const disconnected =
    !connection.connected ||
    connection.state === "BROKER_NOT_CONNECTED" ||
    connection.state === "ACCOUNT_SESSION_MISMATCH";
  return {
    label: "LIVE_DISABLED",
    detail:
      "Connecting a broker does not authorize live trading. Existing authorization and risk controls remain required.",
    state: disconnected ? "LIVE_TRADING_UNAVAILABLE" : "LIVE_TRADING_DISABLED",
  };
}

export function signalMt5Ticket(row: Record<string, unknown>): string | null {
  const pipe =
    row.pipeline && typeof row.pipeline === "object"
      ? (row.pipeline as Record<string, unknown>)
      : {};
  const raw = pipe.ticket ?? row.ticket ?? row.mt5_ticket;
  const n = Number(raw);
  if (!Number.isFinite(n) || n <= 0) return null;
  return String(Math.trunc(n));
}

export function signalWaitingReason(row: Record<string, unknown>): string | null {
  const raw = String(
    row.waiting_reason || row.block_code || row.reject_reason || row.abort_reason || "",
  ).trim();
  return raw || null;
}

export function isTerminalSignalCard(row: Record<string, unknown>): boolean {
  const card = String(row.card_status || "")
    .trim()
    .toUpperCase();
  if (card === "REJECTED" || card === "EXPIRED" || card === "CANCELLED") {
    return true;
  }
  const lifecycle = String(row.signal_lifecycle || row.lifecycle || "")
    .trim()
    .toUpperCase();
  if (lifecycle === "REJECTED" || lifecycle === "EXPIRED" || lifecycle === "CANCELLED") {
    return true;
  }
  return signalExecutionStatusLabel(row) === "REJECTED";
}

export function signalExecutionStatusLabel(row: Record<string, unknown>): string {
  const ticket = signalMt5Ticket(row);
  const card = String(row.card_status || "")
    .trim()
    .toUpperCase();
  if (card === "CLOSED" && ticket) return "CLOSED";
  if (card === "BREAKEVEN" && ticket) return "BREAKEVEN";
  if (card === "TRAILING" && ticket) return "TRAILING";
  if (card === "EXECUTED") return ticket ? "EXECUTED" : "REJECTED";
  if (card === "TRADEABLE") return "EXECUTION_READY";
  if (card === "WAITING") return "WAITING";
  if (card === "RISK_BLOCKED") return "RISK_BLOCKED";
  if (card === "REJECTED") return "REJECTED";
  if (card === "EXPIRED") return "REJECTED";
  const raw = String(row.execution_status || "")
    .trim()
    .toUpperCase();
  if (raw === "LIVE_ELIGIBLE") return "EXECUTION_READY";
  if (raw === "WAITING_FOR_EXECUTION") return "WAITING";
  if (raw === "RISK_BLOCKED") return "RISK_BLOCKED";
  if (raw === "EXECUTION_BLOCKED") return "REJECTED";
  if (raw === "LIVE_TRADING_AUTHORIZED") return "EXECUTION_READY";
  if (raw === "POSITION_OPEN") return ticket ? "EXECUTED" : "WAITING";
  if (raw === "ORDER_SUBMITTED") return ticket ? "EXECUTED" : "WAITING";
  if (raw === "FILLED") return ticket ? "EXECUTED" : "REJECTED";
  if (raw === "READY_FOR_REVIEW") return "WAITING";
  if (raw === "RESEARCH_ONLY" || raw === "NO_ORDER") return "WAITING";
  if (raw === "EXPIRED") return "REJECTED";
  if (ticket) return "EXECUTED";
  return "WAITING";
}

export function signalCardTone(
  row: Record<string, unknown>,
): "neutral" | "success" | "warning" | "danger" | "accent" {
  const label = signalExecutionStatusLabel(row);
  if (label === "EXECUTED" || label === "EXECUTION_READY" || label === "BREAKEVEN") {
    return "success";
  }
  if (label === "WAITING" || label === "TRAILING") {
    return "accent";
  }
  if (label === "RISK_BLOCKED") return "warning";
  if (label === "REJECTED" || label === "CLOSED") return "danger";
  return "neutral";
}

export function signalKindLabel(row: Record<string, unknown>): string {
  if (String(row.kind || "").trim().toUpperCase() === "LIVE_OPPORTUNITY") {
    return "LIVE OPPORTUNITY";
  }
  return "RESEARCH SIGNAL";
}

export function catalogueStatusLabel(state: CatalogueViewState): string {
  if (state === "LIVE_ROWS") return "LIVE_BROKER";
  if (state === "LIVE_EMPTY") return "EMPTY";
  if (state === "NOT_READY") return "LOADING";
  return "CATALOGUE_UNAVAILABLE";
}

export function knownInstrumentCountLabel(
  state: CatalogueViewState,
  count: number,
): string {
  if (state === "LIVE_ROWS" || state === "LIVE_EMPTY") return String(count);
  return "";
}

export function filterMarketRows(
  rows: Record<string, unknown>[],
  filters: MarketFilterState,
): Record<string, unknown>[] {
  const q = filters.q.trim().toUpperCase();
  return rows.filter((row) => {
    if (q) {
      const hay = `${instrumentSymbol(row)} ${instrumentName(row)}`.toUpperCase();
      if (!hay.includes(q)) return false;
    }
    if (filters.assetClass !== "ALL") {
      if (normalizeAssetClass(row.asset_class) !== filters.assetClass) return false;
    }
    if (filters.session !== "ALL" && rowSession(row) !== filters.session) return false;
    if (filters.regime !== "ALL" && rowRegime(row) !== filters.regime) return false;
    if (filters.status !== "ALL" && marketDataState(row) !== filters.status) {
      return false;
    }
    if (filters.freshness !== "ALL" && signalFreshness(row) !== filters.freshness) {
      return false;
    }
    if (filters.direction !== "ALL") {
      if (!hasResearchSignal(row) || signalBoardDirection(row) !== filters.direction) {
        return false;
      }
    }
    return true;
  });
}

export function robotDisplayState(
  session: Record<string, unknown>,
  connection?: ConnectionPresentation,
): RobotDisplayState {
  const view = connection ?? resolveConnectionPresentation(session);
  if (
    view.state === "BROKER_NOT_CONNECTED" ||
    view.state === "ACCOUNT_SESSION_MISMATCH" ||
    view.state === "CONNECTING" ||
    !view.connected
  ) {
    return "BLOCKED";
  }
  const robot = String(session.robot || "").trim().toLowerCase();
  const ux = String(session.ux_state || "").trim().toUpperCase();
  if (robot === "running" || ux === "ROBOT_RUNNING") return "RUNNING";
  if (robot === "paused" || ux === "ROBOT_PAUSED") return "PAUSED";
  if (ux === "ROBOT_READY" || robot === "ready") return "READY";
  if (robot === "stopped" || robot === "disabled") return "STOPPED";
  if (ux === "ATTENTION") return "BLOCKED";
  return "STOPPED";
}

export const RESEARCH_NOT_AUTHORIZATION =
  "RESEARCH · NOT A TRADE AUTHORIZATION";

export const RESEARCH_OPPORTUNITY = "RESEARCH OPPORTUNITY";
export const RESEARCH_SIGNAL = "RESEARCH SIGNAL";

export const SIGNALS_NOT_AUTHORIZATION = RESEARCH_NOT_AUTHORIZATION;

export function passwordClearedAfterSubmit(password: string, submitted: boolean): string {
  return submitted ? "" : password;
}

export type SignalDirectionFilter = "ALL" | "BUY" | "SELL" | "NEUTRAL" | "WATCH";

export type MarketStateFilter = "ALL" | "OPEN" | "CLOSED" | "UNAVAILABLE";

export type SignalSortKey =
  | "strongest"
  | "newest"
  | "confidence"
  | "opportunity"
  | "edge"
  | "risk_reward"
  | "instrument"
  | "asset_class"
  | "signal"
  | "freshness";

export type SignalFilterState = {
  q: string;
  direction: SignalDirectionFilter;
  assetClass: string;
  session: string;
  regime: string;
  confidence: string;
  dataHealth: string;
  marketState: MarketStateFilter;
  age: string;
  freshness: string;
  includeTerminal?: boolean;
};

export const EMPTY_SIGNAL_FILTERS: SignalFilterState = {
  q: "",
  direction: "ALL",
  assetClass: "ALL",
  session: "ALL",
  regime: "ALL",
  confidence: "ALL",
  dataHealth: "ALL",
  marketState: "ALL",
  age: "ALL",
  freshness: "ALL",
};

export const MARKET_UNIVERSE_QUERY_KEY = ["market-universe-snapshot"] as const;
export const SIGNAL_CENTER_QUERY_KEY = ["signal-center-live"] as const;
export const TRADER_POLL_MS = 15_000;
export const UNIVERSE_POLL_MS = 30_000;
export const EXPLANATION_UNAVAILABLE = "EXPLANATION UNAVAILABLE";
export const RESEARCH_INDEPENDENT_COPY =
  "Research is not a trade authorization. Live Gold candles still require a reachable broker connection.";

export type SignalAvailability = CatalogueViewState;

export type SignalFeedState =
  | "LOADING"
  | "DISCONNECTED"
  | "MISMATCH"
  | "CATALOGUE_UNAVAILABLE"
  | "ERROR"
  | "EMPTY"
  | "STALE"
  | "PARTIAL"
  | "LIVE";

/** Broker-independent research feed from GET /signals (signal center). */
export type ResearchAvailability =
  | "NOT_READY"
  | "UNAVAILABLE"
  | "LIVE_EMPTY"
  | "LIVE_ROWS";

export type NormalizedSignalCenter = {
  availability: ResearchAvailability;
  rows: Record<string, unknown>[];
  asOf: string;
  source: string;
  engineLabel: string;
  fabricatedBlocked: boolean;
  countConfirmed: boolean;
  /** Confirmed scan universe size only — null when unknown (never invent 0). */
  universeSize: number | null;
  latencyMs: number | null;
  scannerStatus?: string;
  brokerRequiredForResearch?: boolean;
  /** Research analysis worker health — never live trading. */
  researchAnalysis?: Record<string, unknown>;
  skipReasons?: string[];
  liveTradingState?: string;
  liveAuthorization?: string;
  ordersMaySubmit?: boolean;
};

function optionalConfirmedCount(raw: unknown): number | null {
  if (typeof raw === "number" && Number.isFinite(raw) && raw >= 0) return raw;
  if (typeof raw === "string" && raw.trim() !== "") {
    const n = Number(raw);
    if (Number.isFinite(n) && n >= 0) return n;
  }
  return null;
}

function normalizeAssetClassToken(raw: unknown): string {
  const cls = normalizeAssetClass(raw);
  return cls === "UNKNOWN" ? "OTHER" : cls;
}

/**
 * Map authenticated signal-center payload into trader research rows.
 * Never invents scores. Drops fabricated / synthetic rows.
 */
export function normalizeSignalCenterPayload(
  payload: Record<string, unknown> | null | undefined,
): NormalizedSignalCenter {
  if (payload == null) {
    return {
      availability: "NOT_READY",
      rows: [],
      asOf: "",
      source: "",
      engineLabel: "UNKNOWN",
      fabricatedBlocked: false,
      countConfirmed: false,
      universeSize: null,
      latencyMs: null,
      scannerStatus: undefined,
      brokerRequiredForResearch: false,
      researchAnalysis: undefined,
      skipReasons: undefined,
      liveTradingState: undefined,
      liveAuthorization: undefined,
      ordersMaySubmit: undefined,
    };
  }
  const asOf = String(payload.as_of || "").trim();
  const source = String(payload.source || "").trim();
  const dash =
    payload.dashboard && typeof payload.dashboard === "object"
      ? (payload.dashboard as Record<string, unknown>)
      : {};
  const researchAnalysis =
    payload.research_analysis && typeof payload.research_analysis === "object"
      ? (payload.research_analysis as Record<string, unknown>)
      : undefined;
  const skipReasons = Array.isArray(payload.skip_reasons)
    ? payload.skip_reasons.map((r) => String(r)).filter(Boolean)
    : undefined;
  const universeSize =
    optionalConfirmedCount(payload.universe_size) ??
    optionalConfirmedCount(dash.total_symbols) ??
    optionalConfirmedCount(dash.enabled_symbols);
  const latencyMs =
    optionalConfirmedCount(payload.latency_ms) ??
    optionalConfirmedCount(payload.scan_latency_ms) ??
    optionalConfirmedCount(dash.latency_ms);
  if (payload.fabricated === true || payload.test_synthetic === true) {
    return {
      availability: "LIVE_EMPTY",
      rows: [],
      asOf,
      source,
      engineLabel: "RESEARCH",
      fabricatedBlocked: true,
      countConfirmed: true,
      universeSize,
      latencyMs,
      scannerStatus: "NO_ACTIVE_SIGNALS",
      brokerRequiredForResearch: false,
      researchAnalysis,
      skipReasons,
      liveTradingState: String(payload.live_trading_state || "") || undefined,
      liveAuthorization: String(payload.live_authorization || "") || undefined,
      ordersMaySubmit: payload.orders_may_submit === true,
    };
  }
  const items = Array.isArray(payload.items) ? payload.items : [];
  const rows: Record<string, unknown>[] = [];
  for (const raw of items) {
    if (!raw || typeof raw !== "object") continue;
    const item = raw as Record<string, unknown>;
    if (item.test_synthetic === true) continue;
    const symbol = String(item.symbol || "")
      .trim()
      .toUpperCase();
    if (!isValidBrokerSymbol(symbol)) continue;
    const dirRaw = String(item.direction || "NONE")
      .trim()
      .toUpperCase();
    const dir =
      dirRaw === "BUY" || dirRaw === "SELL" || dirRaw === "WAIT" ? dirRaw : "NONE";
    const pipeline =
      item.pipeline && typeof item.pipeline === "object"
        ? (item.pipeline as Record<string, unknown>)
        : {};
    const detail =
      item.detail && typeof item.detail === "object"
        ? (item.detail as Record<string, unknown>)
        : {};
    const edge =
      item.directional_edge ??
      pipeline.directional_edge ??
      detail.directional_edge ??
      item.edge;
    const rank = numericSortValue(item.research_rank_score);
    const stamped = item.time_generated ?? item.as_of ?? asOf;
    const entry =
      item.entry ?? item.entry_candidate ?? detail.entry ?? pipeline.entry;
    const stop =
      item.stop_loss ??
      item.stop ??
      item.SL_candidate ??
      detail.stop_loss ??
      pipeline.stop ??
      pipeline.stop_loss;
    const take =
      item.take_profit ??
      item.target ??
      item.TP_candidate ??
      detail.take_profit ??
      pipeline.target ??
      pipeline.take_profit;
    const price =
      item.price ?? item.mid ?? item.last ?? item.last_price ?? detail.price;
    const bid = item.bid ?? detail.bid;
    const ask = item.ask ?? detail.ask;
    const opportunity =
      item.opportunity_score ?? item.quality ?? pipeline.opportunity_score;
    const signalTypeRaw = String(item.signal_type || item.entry_type || "")
      .trim()
      .toUpperCase();
    const signalType =
      signalTypeRaw === "MARKET" ||
      signalTypeRaw === "LIMIT" ||
      signalTypeRaw === "STOP"
        ? signalTypeRaw
        : undefined;
    rows.push({
      broker_symbol: symbol,
      symbol,
      canonical_symbol: item.canonical_symbol || symbol,
      direction: dir,
      opportunity_score: opportunity,
      directional_edge: edge,
      edge,
      RR: item.rr ?? item.RR,
      rr: item.rr ?? item.RR,
      asset_class: normalizeAssetClassToken(item.asset_class),
      session: item.session,
      regime: pipeline.market_regime ?? item.market_regime ?? item.regime ?? detail.trend,
      timestamp: stamped,
      features_as_of: stamped,
      as_of: stamped,
      reason: item.reasoning ?? item.ai_explanation,
      explanation: item.ai_explanation ?? item.reasoning,
      confidence_state: item.confidence,
      ai_confidence: item.confidence,
      quality: item.quality,
      research_rank_score: rank,
      entry_candidate: entry,
      entry,
      stop_loss: stop,
      SL_candidate: stop,
      take_profit: take,
      TP_candidate: take,
      price,
      mid: item.mid ?? price,
      bid,
      ask,
      signal_type: signalType,
      entry_type: signalType,
      freshness: item.freshness ?? item.data_state,
      data_state: item.data_state ?? item.data_quality,
      has_research_signal: undefined,
      board_status: (() => {
        const raw = item.board_status;
        if (raw == null || raw === "") return undefined;
        const text = String(raw).trim().toUpperCase();
        // Never promote execution / OMS abort codes into research board status.
        const allowed = new Set([
          "QUALIFIED",
          "ANALYZED",
          "DISCOVERED",
          "DATA_READY",
          "SHADOW",
          "MEANINGFUL_RESEARCH",
          "ACTIVE",
          "NEUTRAL",
          "QUEUED",
          "MARKET_CLOSED",
          "DATA_UNAVAILABLE",
          "FAILED",
          "STALE",
          "PARTIAL",
          "BUY",
          "SELL",
          "WAIT",
        ]);
        return allowed.has(text) ? text : undefined;
      })(),
      qualified_research: item.qualified_research === true,
      setup_state: pipeline.setup_state ?? item.setup_state,
      badge: item.badge,
      research_only: true,
      authorizes_trade: false,
      kind:
        String(item.kind || "").toUpperCase() === "LIVE_OPPORTUNITY"
          ? "LIVE_OPPORTUNITY"
          : "RESEARCH_SIGNAL",
      evidence:
        item.evidence && typeof item.evidence === "object"
          ? (item.evidence as Record<string, unknown>)
          : {},
      structure_score: item.structure_score ?? pipeline.structure_score,
      momentum_score: item.momentum_score ?? pipeline.momentum_score,
      volatility_score: item.volatility_score ?? pipeline.volatility_score,
      zone_score: item.zone_score,
      liquidity_score: item.liquidity_score,
      invalidation: item.invalidation,
      blocker: item.blocker,
      research_lifecycle: item.research_lifecycle,
      execution_status: item.execution_status,
      live_eligible: item.live_eligible === true,
      first_blocker: item.first_blocker ?? pipeline.first_blocker,
      ticket: item.ticket ?? pipeline.ticket,
    });
  }
  // Stamp research-signal flag only after honest hasResearchSignal evaluation.
  for (const row of rows) {
    row.has_research_signal = hasResearchSignal({
      ...row,
      has_research_signal: undefined,
    });
  }
  const signalRows = rows.filter((row) => row.has_research_signal === true);
  const scannerStatus = String(
    payload.scanner_status || dash.scanner_status || "",
  )
    .trim()
    .toUpperCase();
  let availability: ResearchAvailability =
    signalRows.length > 0 ? "LIVE_ROWS" : "LIVE_EMPTY";
  if (scannerStatus === "UNAVAILABLE" && signalRows.length === 0) {
    availability = "UNAVAILABLE";
  }
  return {
    availability,
    rows: signalRows,
    asOf,
    source: source || "live_multi_asset_scan",
    engineLabel: "RESEARCH",
    fabricatedBlocked: false,
    countConfirmed: true,
    universeSize,
    latencyMs,
    scannerStatus: scannerStatus || undefined,
    brokerRequiredForResearch: payload.broker_required_for_research === true,
    researchAnalysis,
    skipReasons,
    liveTradingState: String(payload.live_trading_state || "") || undefined,
    liveAuthorization: String(payload.live_authorization || "") || undefined,
    ordersMaySubmit: payload.orders_may_submit === true,
  };
}

export function researchAvailabilityAsCatalogue(
  availability: ResearchAvailability,
): CatalogueViewState {
  if (availability === "LIVE_ROWS") return "LIVE_ROWS";
  if (availability === "LIVE_EMPTY") return "LIVE_EMPTY";
  if (availability === "UNAVAILABLE") return "UNAVAILABLE";
  return "NOT_READY";
}

export function researchFeedState(input: {
  loading: boolean;
  fetchError: boolean;
  availability: ResearchAvailability;
  rows: Record<string, unknown>[];
  fabricatedBlocked?: boolean;
}): SignalFeedState {
  if (input.fetchError) return "ERROR";
  if (input.loading || input.availability === "NOT_READY") return "LOADING";
  if (input.availability === "UNAVAILABLE") return "ERROR";
  if (
    input.fabricatedBlocked ||
    input.availability === "LIVE_EMPTY" ||
    input.rows.length === 0
  ) {
    return "EMPTY";
  }
  const states = input.rows.map((row) => marketDataState(row));
  const live = states.filter((s) => s === "LIVE").length;
  const stale = states.filter((s) => s === "STALE").length;
  if (stale > 0 && live === 0) return "STALE";
  if (stale > 0 || states.some((s) => s === "ERROR" || s === "NO_DATA")) {
    return "PARTIAL";
  }
  return "LIVE";
}

export function researchFeedStateLabel(state: SignalFeedState): string {
  if (state === "ERROR") return "INTELLIGENCE DATA UNAVAILABLE";
  if (state === "EMPTY") return "NO SIGNALS AVAILABLE";
  if (state === "STALE") return "STALE";
  if (state === "PARTIAL") return "PARTIAL";
  if (state === "LOADING") return "LOADING";
  if (state === "LIVE") return "LIVE";
  return signalFeedStateLabel(state);
}

export function researchSignalsEmptyCopy(input: {
  fetchError?: boolean;
  fabricatedBlocked?: boolean;
  empty?: boolean;
  universeSize?: number | null;
  skipReasons?: string[] | null;
  degradedReason?: string | null;
  catalogueSource?: string | null;
  researchStatus?: string | null;
}): { title: string; description: string } {
  if (input.fetchError) {
    return {
      title: "DATA UNAVAILABLE",
      description:
        "QuantForg research signals could not be loaded. This is not zero signals.",
    };
  }
  if (input.fabricatedBlocked) {
    return {
      title: "NO ACTIVE SIGNALS",
      description:
        "Synthetic or fabricated signal payloads are not shown as live research.",
    };
  }
  const reasons = (input.skipReasons || []).map((r) => String(r).trim()).filter(Boolean);
  const degraded = String(input.degradedReason || "").trim();
  const cat = String(input.catalogueSource || "").trim().toUpperCase();
  const researchStatus = String(input.researchStatus || "").trim().toUpperCase();
  if (
    degraded === "broker_catalogue_unavailable" ||
    cat === "UNAVAILABLE" ||
    cat === "ERROR" ||
    researchStatus === "DEGRADED"
  ) {
    const detail =
      reasons[0] ||
      "Broker gold catalogue unavailable. Account-linked analysis needs a connected broker session; public charts use the platform feed.";
    return {
      title: "GOLD ANALYSIS DEGRADED",
      description: detail,
    };
  }
  if (reasons.length > 0) {
    return {
      title: "NO ACTIVE SIGNALS",
      description: reasons.slice(0, 4).join(" · "),
    };
  }
  if (input.universeSize != null && input.universeSize > 0) {
    return {
      title: "NO ACTIVE SIGNALS",
      description: `XAUUSD scanned among ${input.universeSize} catalogue row(s). No qualifying BUY/SELL setup currently exists.`,
    };
  }
  return {
    title: "NO ACTIVE SIGNALS",
    description:
      "No qualifying XAUUSD BUY/SELL setup currently exists.",
  };
}

/** Dashboard Research chip — distinct from Broker / Markets / Live trading. */
export function researchDeskStatusLabel(input: {
  fetchError?: boolean;
  workerStatus?: string | null;
  availability?: string | null;
}): string {
  if (input.fetchError) return "Unavailable";
  const worker = String(input.workerStatus || "").trim().toUpperCase();
  if (worker === "DEGRADED") return "Degraded";
  if (worker === "STOPPED") return "Stopped";
  if (worker === "UNAVAILABLE") return "Unavailable";
  if (worker === "RUNNING" || worker === "READY") return "Running";
  const avail = String(input.availability || "").trim().toUpperCase();
  if (avail === "UNAVAILABLE") return "Degraded";
  if (avail === "NOT_READY") return "Loading";
  return "Running";
}

export function accountConnectionHint(
  connection: ConnectionPresentation,
  layers?: BrokerConnectionLayers,
): { label: string; detail: string } {
  if (connection.state === "ACCOUNT_SESSION_MISMATCH") {
    return {
      label: "ACCOUNT",
      detail: "SESSION MISMATCH",
    };
  }
  if (layers?.authenticated || (connection.connected && connection.ownership === "owned")) {
    return {
      label: "ACCOUNT",
      detail: layers?.tradingPermitted ? "TRADING ENABLED" : "CONNECTED",
    };
  }
  if (layers?.linked) {
    return {
      label: "ACCOUNT",
      detail: "LINKED · NOT AUTHENTICATED",
    };
  }
  return {
    label: "ACCOUNT",
    detail: "NOT CONNECTED",
  };
}

export type AnalysisDeskStatus =
  | "ANALYSIS_RUNNING"
  | "ANALYSIS_READY"
  | "NO_ACTIVE_SIGNALS"
  | "DATA_STALE"
  | "DATA_PARTIAL"
  | "DATA_UNAVAILABLE"
  | "SCANNER_UNAVAILABLE";

export function resolveAnalysisDeskStatus(input: {
  loading: boolean;
  fetchError: boolean;
  availability: ResearchAvailability;
  rows: Record<string, unknown>[];
  fabricatedBlocked?: boolean;
  asOf?: string;
  universeSize?: number | null;
  nowMs?: number;
}): AnalysisDeskStatus {
  if (input.fetchError) return "SCANNER_UNAVAILABLE";
  if (input.loading && input.availability === "NOT_READY") {
    return "ANALYSIS_RUNNING";
  }
  if (input.availability === "UNAVAILABLE") return "DATA_UNAVAILABLE";
  if (input.availability === "NOT_READY") return "ANALYSIS_RUNNING";

  const now = input.nowMs ?? Date.now();
  const asOfMs = input.asOf ? Date.parse(input.asOf) : Number.NaN;
  const ageMs = Number.isFinite(asOfMs) ? now - asOfMs : null;
  const stale = ageMs != null && ageMs > 15 * 60 * 1000;

  if (input.rows.length > 0) {
    const states = input.rows.map((row) => marketDataState(row));
    if (states.some((s) => s === "STALE") && !states.some((s) => s === "LIVE")) {
      return "DATA_STALE";
    }
    if (states.some((s) => s === "ERROR" || s === "NO_DATA" || s === "STALE")) {
      return "DATA_PARTIAL";
    }
    if (stale) return "DATA_STALE";
    return "ANALYSIS_READY";
  }

  if (input.fabricatedBlocked) return "NO_ACTIVE_SIGNALS";
  if (stale) return "DATA_STALE";
  if (input.availability === "LIVE_EMPTY") return "NO_ACTIVE_SIGNALS";
  return "NO_ACTIVE_SIGNALS";
}

export function analysisDeskStatusLabel(status: AnalysisDeskStatus): string {
  if (status === "ANALYSIS_RUNNING") return "ANALYSIS RUNNING";
  if (status === "ANALYSIS_READY") return "ANALYSIS READY";
  if (status === "NO_ACTIVE_SIGNALS") return "NO ACTIVE SIGNALS";
  if (status === "DATA_STALE") return "DATA STALE";
  if (status === "DATA_PARTIAL") return "DATA PARTIAL";
  if (status === "DATA_UNAVAILABLE") return "DATA UNAVAILABLE";
  return "SCANNER UNAVAILABLE";
}

export function knownUniverseCountLabel(
  size: number | null | undefined,
  confirmed: boolean,
): string {
  if (!confirmed || size == null) return "—";
  return String(size);
}

export function latencyLabel(ms: number | null | undefined): string {
  if (ms == null || !Number.isFinite(ms)) return "—";
  return `${Math.round(ms)} ms`;
}

/** Live trading robot is separate from research analysis — never conflate. */
export function liveTradingLabel(session: Record<string, unknown>): string {
  const state = String(
    session.live_trading_state || session.liveTradingState || "",
  )
    .trim()
    .toUpperCase();
  if (state === "ENABLED" || state === "LIVE_ENABLED") {
    return "LIVE TRADING AUTHORIZED";
  }
  const auth = String(session.live_authorization || "").trim().toUpperCase();
  if (auth === "LIVE_ENABLED") return "LIVE TRADING AUTHORIZED";
  if (auth === "EXECUTION_BLOCKED") return "EXECUTION BLOCKED";
  const trading =
    session.trading_enabled === true || session.execution_permitted === true;
  if (trading) return "LIVE TRADING AUTHORIZED";
  return "LIVE TRADING OFF";
}

export function signalAvailability(
  catalogue: CatalogueViewState,
): SignalAvailability {
  return catalogue;
}

export function signalBoardDirection(row: Record<string, unknown>): string {
  const dir = rowDirection(row);
  if (dir === "WAIT" || dir === "WATCH" || dir === "NONE") return "NEUTRAL";
  return dir;
}

/** Map instrument data quality into OPEN / CLOSED / UNAVAILABLE market state. */
export function marketStateBucket(row: Record<string, unknown>): MarketStateFilter {
  const state = marketDataState(row);
  if (state === "MARKET_CLOSED") return "CLOSED";
  if (
    state === "LIVE" ||
    state === "STALE" ||
    state === "INSUFFICIENT_HISTORY"
  ) {
    return "OPEN";
  }
  if (
    state === "NO_DATA" ||
    state === "DISABLED" ||
    state === "UNSUPPORTED" ||
    state === "ERROR" ||
    state === "CATALOGUE_UNAVAILABLE" ||
    state === "UNKNOWN"
  ) {
    return "UNAVAILABLE";
  }
  return "UNAVAILABLE";
}

export function researchLifecycleLabel(row: Record<string, unknown>): string {
  const raw = String(
    row.research_lifecycle ||
      (row.scorecard && typeof row.scorecard === "object"
        ? (row.scorecard as Record<string, unknown>).RESEARCH_LIFECYCLE
        : "") ||
      "",
  )
    .trim()
    .toUpperCase();
  if (raw) return raw.replaceAll("_", " ");
  const market = marketStateBucket(row);
  if (market === "CLOSED") return "MARKET CLOSED";
  if (market === "UNAVAILABLE") return "DATA UNAVAILABLE";
  if (hasResearchSignal(row)) return "ANALYZED";
  return "READY";
}

export type ResearchLifecycleCounts = {
  analyzed: number;
  ready: number;
  queued: number;
  closed: number;
  unavailable: number;
  failed: number;
  unsupported: number;
};

/** Honest per-instrument lifecycle tallies from catalogue rows. Never invents. */
export function researchLifecycleCounts(
  rows: Record<string, unknown>[],
): ResearchLifecycleCounts {
  const out: ResearchLifecycleCounts = {
    analyzed: 0,
    ready: 0,
    queued: 0,
    closed: 0,
    unavailable: 0,
    failed: 0,
    unsupported: 0,
  };
  for (const row of rows) {
    const label = researchLifecycleLabel(row).replaceAll(" ", "_");
    if (label === "ANALYZED") out.analyzed += 1;
    else if (label === "READY") out.ready += 1;
    else if (label === "QUEUED") out.queued += 1;
    else if (label === "MARKET_CLOSED") out.closed += 1;
    else if (label === "FAILED") out.failed += 1;
    else if (label === "UNSUPPORTED") out.unsupported += 1;
    else out.unavailable += 1;
  }
  return out;
}

export function isActionableDirection(dir: string): boolean {
  return dir === "BUY" || dir === "SELL";
}

function evidenceBag(row: Record<string, unknown>): Record<string, unknown> {
  return row.evidence && typeof row.evidence === "object"
    ? (row.evidence as Record<string, unknown>)
    : {};
}

export function presentField(value: unknown): string {
  if (value == null || value === "") return "Not available";
  const text = String(value).trim();
  if (!text || text === "—" || text.toUpperCase() === "UNKNOWN") {
    return "Not available";
  }
  return text;
}

/** Market price — honest unavailable copy when feed lacks a quote. */
export function presentPrice(value: unknown): string {
  if (value == null || value === "" || value === "UNKNOWN" || value === "—") {
    return "Price unavailable";
  }
  const formatted = priceDisplay(value);
  return formatted === "—" ? "Price unavailable" : formatted;
}

/** Structure level (Entry / SL / TP) — never coerce missing to 0. */
export function presentLevel(
  value: unknown,
  _label: "Entry" | "SL" | "TP" = "Entry",
): string {
  void _label;
  if (value == null || value === "" || value === "UNKNOWN" || value === "—") {
    return "Not available";
  }
  const formatted = priceDisplay(value);
  return formatted === "—" ? "Not available" : formatted;
}

export function mergeResearchSignalFields(
  rows: Record<string, unknown>[],
  researchSignals: Record<string, unknown>[],
): Record<string, unknown>[] {
  if (researchSignals.length === 0) return rows;
  const byKey = new Map<string, Record<string, unknown>>();
  for (const sig of researchSignals) {
    const key = instrumentSymbol(sig).toUpperCase();
    if (key) byKey.set(key, sig);
  }
  return rows.map((row) => {
    const extra = byKey.get(instrumentSymbol(row).toUpperCase());
    if (!extra) return row;
    return {
      ...row,
      entry_candidate: row.entry_candidate ?? extra.entry_candidate ?? extra.entry,
      entry: row.entry ?? extra.entry ?? extra.entry_candidate,
      sl_candidate: row.sl_candidate ?? extra.SL_candidate ?? extra.sl_candidate,
      SL_candidate: row.SL_candidate ?? extra.SL_candidate ?? extra.sl_candidate,
      stop_loss: row.stop_loss ?? extra.stop_loss ?? extra.SL_candidate,
      tp_candidate: row.tp_candidate ?? extra.TP_candidate ?? extra.tp_candidate,
      TP_candidate: row.TP_candidate ?? extra.TP_candidate ?? extra.tp_candidate,
      take_profit: row.take_profit ?? extra.take_profit ?? extra.TP_candidate,
      price: row.price ?? extra.price ?? extra.mid,
      mid: row.mid ?? extra.mid ?? extra.price,
      bid: row.bid ?? extra.bid,
      ask: row.ask ?? extra.ask,
      signal_id: row.signal_id ?? extra.signal_id,
      reason: row.reason ?? extra.reason,
    };
  });
}

export function signalTimestamp(row: Record<string, unknown>): string {
  const raw =
    row.timestamp ??
    row.features_as_of ??
    row.market_timestamp ??
    row.data_timestamp ??
    row.as_of;
  return presentField(raw) === "Not available" ? "" : String(raw);
}

export function parseSignalTime(row: Record<string, unknown>): number | null {
  const raw = signalTimestamp(row);
  if (!raw) return null;
  const ms = Date.parse(raw);
  return Number.isFinite(ms) ? ms : null;
}

export type SignalAgeBucket = "RECENT" | "STALE" | "UNKNOWN";

export function signalAgeBucket(row: Record<string, unknown>): SignalAgeBucket {
  const ms = parseSignalTime(row);
  if (ms == null) return "UNKNOWN";
  const ageMs = Date.now() - ms;
  if (!Number.isFinite(ageMs) || ageMs < 0) return "UNKNOWN";
  return ageMs <= 15 * 60 * 1000 ? "RECENT" : "STALE";
}

export function signalConfidence(row: Record<string, unknown>): string {
  return presentField(row.confidence_state ?? row.ai_confidence);
}

export function isHighConfidence(row: Record<string, unknown>): boolean {
  return row.qualified_research === true || row.board_status === "QUALIFIED";
}

function numericSortValue(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && value.trim() !== "") {
    const n = Number(value);
    if (Number.isFinite(n)) return n;
  }
  return null;
}

export function filterSignalRows(
  rows: Record<string, unknown>[],
  filters: SignalFilterState,
): Record<string, unknown>[] {
  return rows.filter((row) => {
    if (filters.includeTerminal !== true && isTerminalSignalCard(row)) {
      return false;
    }
    const q = (filters.q || "").trim().toUpperCase();
    if (q) {
      const hay = `${instrumentSymbol(row)} ${instrumentName(row)}`.toUpperCase();
      if (!hay.includes(q)) return false;
    }
    if (filters.direction !== "ALL") {
      const want = filters.direction === "WATCH" ? "NEUTRAL" : filters.direction;
      if (signalBoardDirection(row) !== want) return false;
    }
    if (
      filters.assetClass !== "ALL" &&
      normalizeAssetClass(row.asset_class) !== filters.assetClass
    ) {
      return false;
    }
    if (filters.session !== "ALL" && rowSession(row) !== filters.session) {
      return false;
    }
    if (filters.regime !== "ALL" && rowRegime(row) !== filters.regime) {
      return false;
    }
    if (filters.confidence !== "ALL") {
      const conf = String(row.confidence_state || row.ai_confidence || "")
        .trim()
        .toUpperCase();
      if (conf !== filters.confidence) return false;
    }
    if (filters.dataHealth !== "ALL" && marketDataState(row) !== filters.dataHealth) {
      return false;
    }
    if (
      filters.marketState !== "ALL" &&
      marketStateBucket(row) !== filters.marketState
    ) {
      return false;
    }
    if (filters.age !== "ALL" && signalAgeBucket(row) !== filters.age) return false;
    if (filters.freshness !== "ALL" && signalFreshness(row) !== filters.freshness) {
      return false;
    }
    return true;
  });
}

export function sortSignalRows(
  rows: Record<string, unknown>[],
  sort: SignalSortKey,
): Record<string, unknown>[] {
  if (sort === "strongest") return defaultSortedSignals(rows);
  const copy = [...rows];
  const missingLast = (n: number | null): number =>
    n == null ? Number.NEGATIVE_INFINITY : n;
  copy.sort((a, b) => {
    if (sort === "instrument") {
      return instrumentSymbol(a).localeCompare(instrumentSymbol(b));
    }
    if (sort === "asset_class") {
      return normalizeAssetClass(a.asset_class).localeCompare(
        normalizeAssetClass(b.asset_class),
      );
    }
    if (sort === "newest") {
      return (parseSignalTime(b) ?? 0) - (parseSignalTime(a) ?? 0);
    }
    if (sort === "confidence") {
      const av = missingLast(numericSortValue(a.confidence_state ?? a.ai_confidence));
      const bv = missingLast(numericSortValue(b.confidence_state ?? b.ai_confidence));
      if (bv !== av) return bv - av;
      return String(signalConfidence(a)).localeCompare(String(signalConfidence(b)));
    }
    if (sort === "opportunity") {
      return (
        missingLast(numericSortValue(b.opportunity_score ?? b.opportunity)) -
        missingLast(numericSortValue(a.opportunity_score ?? a.opportunity))
      );
    }
    if (sort === "edge") {
      return (
        missingLast(numericSortValue(b.directional_edge ?? b.edge)) -
        missingLast(numericSortValue(a.directional_edge ?? a.edge))
      );
    }
    if (sort === "risk_reward") {
      return (
        missingLast(numericSortValue(b.RR ?? b.rr)) -
        missingLast(numericSortValue(a.RR ?? a.rr))
      );
    }
    if (sort === "freshness") {
      const rank = (row: Record<string, unknown>): number => {
        const fresh = signalFreshness(row);
        if (fresh === "LIVE") return 5;
        if (fresh === "RECENT") return 4;
        if (fresh === "STALE") return 3;
        if (fresh === "PARTIAL") return 2;
        if (fresh === "UNAVAILABLE") return 1;
        return 0;
      };
      const delta = rank(b) - rank(a);
      if (delta !== 0) return delta;
      return instrumentSymbol(a).localeCompare(instrumentSymbol(b));
    }
    if (sort === "signal") {
      const rank = (row: Record<string, unknown>): number => {
        if (!hasResearchSignal(row)) return 0;
        const dir = signalBoardDirection(row);
        if (dir === "BUY") return 3;
        if (dir === "SELL") return 2;
        return 1;
      };
      const delta = rank(b) - rank(a);
      if (delta !== 0) return delta;
      return instrumentSymbol(a).localeCompare(instrumentSymbol(b));
    }
    return 0;
  });
  return copy;
}

/** Prefer backend research rank when present; never invent a composite. */
export function defaultSortedSignals(
  rows: Record<string, unknown>[],
): Record<string, unknown>[] {
  const hasRank = rows.some(
    (row) => numericSortValue(row.research_rank_score) != null,
  );
  if (!hasRank) return sortSignalRows(rows, "newest");
  const copy = [...rows];
  copy.sort((a, b) => {
    const av = numericSortValue(a.research_rank_score);
    const bv = numericSortValue(b.research_rank_score);
    if (av == null && bv == null) return 0;
    if (av == null) return 1;
    if (bv == null) return -1;
    return bv - av;
  });
  return copy;
}

export type SignalWhyFactor = { label: string; value: string };

const WHY_KEYS: Array<{ key: string; label: string }> = [
  { key: "WHY_THIS_MARKET", label: "Market" },
  { key: "WHY_THIS_DIRECTION", label: "Direction" },
  { key: "WHY_NOW", label: "Timing" },
  { key: "REGIME", label: "Market regime" },
  { key: "MOMENTUM", label: "Momentum" },
  { key: "VOLATILITY", label: "Volatility" },
  { key: "STRUCTURE_EVIDENCE", label: "Structure" },
  { key: "LIQUIDITY_EVIDENCE", label: "Liquidity" },
  { key: "ZONE_EVIDENCE", label: "Zone" },
  { key: "DATA_FRESHNESS", label: "Data quality" },
  { key: "RISK_CONDITIONS", label: "Risk context" },
  { key: "BLOCKERS", label: "Blockers" },
];

export function signalWhyFactors(row: Record<string, unknown>): SignalWhyFactor[] {
  const ev = evidenceBag(row);
  const out: SignalWhyFactor[] = [];
  const direction = signalBoardDirection(row);
  const rawDir = presentField(row.direction ?? row.signal_direction ?? row.signal);
  if (rawDir !== "Not available" && direction && direction !== "UNKNOWN") {
    out.push({ label: "Direction", value: direction });
  }
  const condition = presentField(
    row.market_condition ?? row.data_state ?? ev.REGIME ?? row.regime,
  );
  if (condition !== "Not available") {
    out.push({ label: "Market condition", value: condition });
  }
  const reason = presentField(row.reason ?? row.explanation ?? row.reasoning);
  if (reason !== "Not available") {
    out.push({ label: "Why this signal exists", value: reason });
  }
  const prefers = presentField(ev.WHY_THIS_DIRECTION);
  if (prefers !== "Not available" && prefers !== direction) {
    out.push({ label: "Why the model prefers this direction", value: prefers });
  }
  for (const item of WHY_KEYS) {
    const shown = presentField(ev[item.key]);
    if (shown === "Not available") continue;
    if (out.some((f) => f.label === item.label)) continue;
    out.push({ label: item.label, value: shown });
  }
  const scoreFallbacks: Array<{ label: string; value: unknown }> = [
    { label: "Trend / structure", value: row.structure_score ?? ev.STRUCTURE_EVIDENCE },
    { label: "Momentum", value: row.momentum_score ?? ev.MOMENTUM },
    { label: "Volatility", value: row.volatility_score ?? ev.VOLATILITY },
    { label: "Liquidity", value: row.liquidity_score ?? ev.LIQUIDITY_EVIDENCE },
    { label: "Invalidation", value: row.invalidation ?? ev.INVALIDATION },
  ];
  for (const item of scoreFallbacks) {
    const shown = presentField(item.value);
    if (shown === "Not available") continue;
    if (out.some((f) => f.label === item.label)) continue;
    out.push({ label: item.label, value: shown });
  }
  const session = presentField(row.session ?? row.trading_session);
  if (session !== "Not available" && !out.some((f) => f.label === "Session")) {
    out.push({ label: "Session", value: session });
  }
  return out;
}

/** One-line Why preview from real evidence — never invents prose. */
export function signalWhyPreview(row: Record<string, unknown>): string {
  const factors = signalWhyFactors(row);
  if (factors.length === 0) return EXPLANATION_UNAVAILABLE;
  const preferred = ["Why this signal exists", "Direction", "Timing", "Market regime", "Momentum"];
  for (const label of preferred) {
    const hit = factors.find((f) => f.label === label);
    if (hit && hit.value.trim()) {
      return hit.value.length > 140 ? `${hit.value.slice(0, 137)}…` : hit.value;
    }
  }
  const first = factors[0];
  if (!first) return EXPLANATION_UNAVAILABLE;
  const text = `${first.label}: ${first.value}`;
  return text.length > 140 ? `${text.slice(0, 137)}…` : text;
}

const LIMITED_EXPLANATION =
  "Signal explanation is limited because supporting evidence is currently unavailable.";

/**
 * Short human-readable explanation from actual evidence only.
 * Never invents technical facts that are not on the row.
 */
export function signalHumanExplanation(row: Record<string, unknown>): string {
  const factors = signalWhyFactors(row);
  const backend = factors
    .find((factor) => factor.label === "Why this signal exists")
    ?.value.trim();
  if (backend && backend !== "Not available") return backend;

  const symbol = String(row.broker_symbol || row.symbol || "").trim() || "this instrument";
  const dir = signalBoardDirection(row);
  if (dir !== "BUY" && dir !== "SELL" && dir !== "NEUTRAL") {
    return LIMITED_EXPLANATION;
  }
  if (dir === "NEUTRAL") {
    return `QuantForg does not currently have an actionable BUY or SELL direction on ${symbol}.`;
  }

  const bits: string[] = [
    `QuantForg currently has a ${dir} research bias on ${symbol}.`,
  ];
  const regime = presentField(rowRegime(row));
  if (regime !== "Not available") {
    bits.push(`Reported market regime: ${regime}.`);
  }
  for (const label of [
    "Momentum",
    "Trend / structure",
    "Structure",
    "Why the model prefers this direction",
  ]) {
    const hit = factors.find((factor) => factor.label === label)?.value.trim();
    if (hit && hit !== "Not available") {
      bits.push(label === "Why the model prefers this direction" ? hit : `${label}: ${hit}.`);
    }
  }
  const sl = presentLevel(row.stop_loss ?? row.SL_candidate, "SL");
  if (sl !== "Not available") {
    bits.push(`Risk is defined by the displayed stop-loss (${sl}).`);
  }
  bits.push("This is research intelligence, not authorization to trade.");
  return bits.join(" ");
}

export function signalUpdatedAgo(row: Record<string, unknown>, nowMs = Date.now()): string {
  const raw = signalTimestamp(row);
  if (!raw) return "Not available";
  const ms = Date.parse(String(raw));
  if (!Number.isFinite(ms)) return "Not available";
  const diffSec = Math.round((nowMs - ms) / 1000);
  if (!Number.isFinite(diffSec) || diffSec < 0) return "Not available";
  if (diffSec < 60) return `${Math.max(0, diffSec)}s ago`;
  const mins = Math.round(diffSec / 60);
  if (mins < 60) return `${mins}m ago`;
  const hrs = Math.round(mins / 60);
  return `${hrs}h ago`;
}

export function presentUnavailable(value: unknown): string {
  const shown = String(value ?? "").trim();
  if (
    !shown ||
    shown === "—" ||
    shown === "UNKNOWN" ||
    shown === "Not available" ||
    shown === "Price unavailable" ||
    shown === "N/A"
  ) {
    return "N/A";
  }
  return shown;
}

export function signalStrengthBand(row: Record<string, unknown>): string {
  const raw = numericSortValue(row.research_rank_score);
  const n = raw ?? numericSortValue(row.opportunity_score);
  if (n == null) return "Not available";
  if (n >= 80) return "Strong";
  if (n >= 50) return "Moderate";
  return "Developing";
}

/** Score as an integer, or N/A — never fabricated. */
export function signalScoreDisplay(row: Record<string, unknown>): string {
  const n =
    numericSortValue(row.research_rank_score) ?? numericSortValue(row.opportunity_score);
  if (n == null) return "N/A";
  return String(Math.round(n));
}

/** Risk/reward as 2.4R, or N/A — never fabricated. */
export function signalRiskRewardDisplay(row: Record<string, unknown>): string {
  const n = numericSortValue(row.RR ?? row.rr ?? row.risk_reward);
  if (n == null) return "N/A";
  const shown = Number.isInteger(n) ? String(n) : n.toFixed(1);
  return `${shown}R`;
}

/** Honest coverage from research worker health — never invents 100%. */
export function researchCoverageLabel(health: Record<string, unknown> | undefined): string {
  if (!health) return "—";
  const pct = health.coverage_pct;
  if (typeof pct === "number" && Number.isFinite(pct)) {
    return `${pct}%`;
  }
  if (typeof pct === "string" && pct.trim() && pct !== "UNAVAILABLE") {
    return pct.endsWith("%") ? pct : `${pct}%`;
  }
  const eligible =
    optionalConfirmedCount(health.instruments_eligible) ??
    optionalConfirmedCount(health.instruments_discovered);
  const analyzed = optionalConfirmedCount(health.instruments_analyzed);
  if (eligible != null && eligible > 0 && analyzed != null) {
    const pctNum = Math.min(100, Math.max(0, (analyzed / eligible) * 100));
    return `${Math.round(pctNum * 10) / 10}%`;
  }
  return "—";
}

export function researchProgressCopy(health: Record<string, unknown> | undefined): string | null {
  if (!health) return null;
  const discovered = optionalConfirmedCount(health.instruments_discovered);
  const eligible = optionalConfirmedCount(health.instruments_eligible);
  const analyzed = optionalConfirmedCount(health.instruments_analyzed);
  if (analyzed == null) return null;
  if (eligible != null) {
    return `Analyzing ${analyzed.toLocaleString()} / ${eligible.toLocaleString()} eligible`;
  }
  if (discovered != null) {
    return `Analyzing ${analyzed.toLocaleString()} / ${discovered.toLocaleString()} instruments`;
  }
  return null;
}

export type SignalFreshness =
  | "LIVE"
  | "RECENT"
  | "STALE"
  | "PARTIAL"
  | "UNAVAILABLE";

/** Honesty map from existing quality/age fields. Never infers LIVE from page open. */
export function signalFreshness(row: Record<string, unknown>): SignalFreshness {
  const state = marketDataState(row);
  if (
    state === "CATALOGUE_UNAVAILABLE" ||
    state === "ERROR" ||
    state === "NO_DATA" ||
    state === "UNSUPPORTED" ||
    state === "DISABLED"
  ) {
    return "UNAVAILABLE";
  }
  if (state === "STALE") return "STALE";
  if (state === "INSUFFICIENT_HISTORY" || state === "MARKET_CLOSED") return "PARTIAL";
  if (state === "LIVE") {
    return signalAgeBucket(row) === "STALE" ? "STALE" : "LIVE";
  }
  const age = signalAgeBucket(row);
  if (age === "RECENT") return "RECENT";
  if (age === "STALE") return "STALE";
  return "UNAVAILABLE";
}

/** Display label — never imply live trade from data freshness. */
export function signalFreshnessLabel(freshness: SignalFreshness | string): string {
  if (freshness === "LIVE") return "LIVE DATA";
  if (freshness === "RECENT") return "RECENT";
  if (freshness === "STALE") return "STALE";
  if (freshness === "PARTIAL") return "PARTIAL";
  if (freshness === "UNAVAILABLE") return "DATA UNAVAILABLE";
  return String(freshness || "DATA UNAVAILABLE");
}

export function signalStrength(row: Record<string, unknown>): string {
  const rank = numericSortValue(row.research_rank_score);
  if (rank != null) return String(rank);
  const conf = signalConfidence(row);
  if (conf !== "Not available") return conf;
  return "UNKNOWN";
}

export function signalTimestampLabel(row: Record<string, unknown>): string {
  const raw = signalTimestamp(row);
  return raw || "—";
}

export function lastUpdatedCopy(raw: unknown, nowMs = Date.now()): string {
  if (raw == null || raw === "") return "";
  const ms = typeof raw === "number" ? raw : Date.parse(String(raw));
  if (!Number.isFinite(ms)) return "";
  const diffSec = Math.round((nowMs - ms) / 1000);
  if (!Number.isFinite(diffSec) || diffSec < 0) return "";
  if (diffSec < 60) return `Last updated ${diffSec} seconds ago`;
  const mins = Math.round(diffSec / 60);
  if (mins < 60) return `Last updated ${mins} minute${mins === 1 ? "" : "s"} ago`;
  const hrs = Math.round(mins / 60);
  return `Last updated ${hrs} hour${hrs === 1 ? "" : "s"} ago`;
}

export function marketSignalLabel(row: Record<string, unknown>): string {
  if (!hasResearchSignal(row)) return "NO SIGNAL";
  const status = presentField(row.board_status || row.setup_state);
  if (status !== "Not available") return status;
  const dir = signalBoardDirection(row);
  if (dir === "BUY" || dir === "SELL") return dir;
  if (dir === "NEUTRAL" || dir === "WATCH") return "NEUTRAL";
  return "UNKNOWN";
}

export function marketDirectionLabel(row: Record<string, unknown>): string {
  if (!hasResearchSignal(row)) return "—";
  const dir = signalBoardDirection(row);
  if (!dir || dir === "UNKNOWN") return "UNAVAILABLE";
  return dir;
}

export function researchMetricDisplay(
  row: Record<string, unknown>,
  value: unknown,
): string {
  if (!hasResearchSignal(row)) return "—";
  return scoreDisplay(value);
}

export function connectionShortLabel(state: ConnectionDisplayState): string {
  if (state === "CONNECTED") return "CONNECTED";
  if (state === "CONNECTING") return "CONNECTING";
  if (state === "ACCOUNT_SESSION_MISMATCH") return "SESSION MISMATCH";
  if (state === "OWNERSHIP_UNVERIFIED") return "NOT OWNED";
  if (state === "BROKER_NOT_CONNECTED") return "BROKER NOT CONNECTED";
  if (state === "DISCONNECTED") return "DISCONNECTED";
  return "UNAVAILABLE";
}

export function positionExposureLabel(side: unknown): "LONG" | "SHORT" | "—" {
  const raw = positionSideLabel(side);
  if (raw === "BUY") return "LONG";
  if (raw === "SELL") return "SHORT";
  return "—";
}

export function accountHealthSummary(
  items: AccountHealthItem[],
): "Healthy" | "Attention" | "Unavailable" {
  if (items.length === 0) return "Unavailable";
  const states = items.map((item) => item.state);
  if (states.every((s) => s === "Healthy")) return "Healthy";
  if (states.every((s) => s === "Unavailable" || s === "Blocked")) return "Unavailable";
  return "Attention";
}

export type SignalSummary = {
  available: boolean;
  active: string;
  highConfidence: string;
  buy: string;
  sell: string;
  neutral: string;
  watch: string;
  markets: string;
  assetClasses: string;
  lastUpdate: string;
  strongest: string;
  strongestEdge: string;
};

function countOrDash(available: boolean, n: number): string {
  return available ? String(n) : "—";
}

export function signalSummary(input: {
  availability: SignalAvailability;
  rows: Record<string, unknown>[];
  instrumentCount: number;
  lastUpdate: unknown;
}): SignalSummary {
  const live =
    input.availability === "LIVE_ROWS" || input.availability === "LIVE_EMPTY";
  if (!live) {
    return {
      available: false,
      active: "—",
      highConfidence: "—",
      buy: "—",
      sell: "—",
      neutral: "—",
      watch: "—",
      markets: "—",
      assetClasses: "—",
      lastUpdate:
        presentField(input.lastUpdate) === "Not available"
          ? "—"
          : String(input.lastUpdate),
      strongest: "—",
      strongestEdge: "—",
    };
  }
  const dirs = input.rows.map(signalBoardDirection);
  return {
    available: true,
    active: countOrDash(true, dirs.filter(isActionableDirection).length),
    highConfidence: countOrDash(true, input.rows.filter(isHighConfidence).length),
    buy: countOrDash(true, dirs.filter((d) => d === "BUY").length),
    sell: countOrDash(true, dirs.filter((d) => d === "SELL").length),
    neutral: countOrDash(
      true,
      dirs.filter((d) => d === "WATCH" || d === "NONE" || d === "NEUTRAL").length,
    ),
    watch: countOrDash(true, dirs.filter((d) => d === "NEUTRAL" || d === "WATCH").length),
    markets: countOrDash(true, input.instrumentCount),
    assetClasses: countOrDash(true, presentAssetClasses(input.rows).length),
    lastUpdate:
      presentField(input.lastUpdate) === "Not available"
        ? "—"
        : String(input.lastUpdate),
    strongest: strongestSetupLabel(input.rows, input.availability),
    strongestEdge: strongestEdgeLabel(input.rows, input.availability),
  };
}

export function strongestSetupLabel(
  rows: Record<string, unknown>[],
  availability: SignalAvailability,
): string {
  if (availability !== "LIVE_ROWS") return "—";
  const top = defaultSortedSignals(rows).find((row) =>
    isActionableDirection(signalBoardDirection(row)),
  );
  if (!top) return "—";
  const symbol = instrumentSymbol(top);
  const dir = signalBoardDirection(top);
  return symbol ? `${symbol} ${dir}` : "—";
}

export function strongestEdgeLabel(
  rows: Record<string, unknown>[],
  availability: SignalAvailability,
): string {
  if (availability !== "LIVE_ROWS") return "—";
  const top = defaultSortedSignals(rows).find((row) =>
    isActionableDirection(signalBoardDirection(row)),
  );
  if (!top) return "—";
  return scoreDisplay(top.directional_edge ?? top.edge);
}

export function topResearchOpportunities(
  rows: Record<string, unknown>[],
  availability: SignalAvailability,
  limit = 4,
): Record<string, unknown>[] {
  if (availability !== "LIVE_ROWS" || limit <= 0) return [];
  return defaultSortedSignals(rows)
    .filter((row) => isActionableDirection(signalBoardDirection(row)))
    .slice(0, limit);
}

export function signalFeedState(input: {
  loading: boolean;
  noBroker: boolean;
  mismatch: boolean;
  snapshotError: boolean;
  availability: SignalAvailability;
  rows: Record<string, unknown>[];
}): SignalFeedState {
  if (input.noBroker) return "DISCONNECTED";
  if (input.mismatch) return "MISMATCH";
  if (input.snapshotError) return "ERROR";
  if (input.availability === "UNAVAILABLE") return "CATALOGUE_UNAVAILABLE";
  if (input.loading || input.availability === "NOT_READY") return "LOADING";
  if (input.availability === "LIVE_EMPTY") return "EMPTY";
  if (input.rows.length === 0) return "EMPTY";
  const states = input.rows.map((row) => marketDataState(row));
  const live = states.filter((s) => s === "LIVE").length;
  const stale = states.filter((s) => s === "STALE").length;
  if (stale > 0 && live === 0) return "STALE";
  if (stale > 0 || states.some((s) => s === "ERROR" || s === "NO_DATA")) return "PARTIAL";
  return "LIVE";
}

export function signalFeedStateLabel(state: SignalFeedState): string {
  if (state === "DISCONNECTED") return "BROKER NOT CONNECTED";
  if (state === "MISMATCH") return "ACCOUNT_SESSION_MISMATCH";
  if (state === "CATALOGUE_UNAVAILABLE") return "CATALOGUE UNAVAILABLE";
  if (state === "ERROR") return "ERROR";
  if (state === "EMPTY") return "NO SIGNALS";
  if (state === "STALE") return "STALE DATA";
  if (state === "PARTIAL") return "PARTIAL DATA";
  if (state === "LOADING") return "LOADING";
  return "LIVE";
}

export function unavailableSignalsTitle(reason: {
  noBroker?: boolean;
  mismatch?: boolean;
  catalogue?: CatalogueViewState;
}): { title: string; description: string } {
  if (reason.noBroker) {
    return {
      title: "SIGNALS UNAVAILABLE",
      description:
        "BROKER NOT CONNECTED. Connect and verify your broker to load live market intelligence.",
    };
  }
  if (reason.mismatch) {
    return {
      title: "SIGNALS UNAVAILABLE",
      description: "ACCOUNT SESSION MISMATCH. Reconnect your own broker account.",
    };
  }
  if (reason.catalogue === "UNAVAILABLE") {
    return {
      title: "SIGNALS UNAVAILABLE",
      description:
        "Market intelligence is currently unavailable. This is not zero signals.",
    };
  }
  return {
    title: "SIGNALS UNAVAILABLE",
    description: "Live signal data is not available for this account.",
  };
}

export function dataSourceLabel(input: {
  liveBroker: boolean;
  catalogueSource: unknown;
}): string {
  const source = String(input.catalogueSource || "").trim().toUpperCase();
  if (input.liveBroker && source === "LIVE_BROKER") {
    return "LIVE_BROKER";
  }
  if (source === "UNAVAILABLE" || source === "CATALOGUE_UNAVAILABLE") {
    return "CATALOGUE UNAVAILABLE";
  }
  if (!source) return "UNAVAILABLE";
  return "UNAVAILABLE";
}

export type HealthTone = "Healthy" | "Attention" | "Unavailable" | "Blocked";

export type AccountHealthItem = {
  id: string;
  label: string;
  state: HealthTone;
  detail: string;
};

export function moneyDisplay(value: unknown, available: boolean): string {
  if (!available) return "Unavailable";
  const raw = numericDisplay(value);
  return raw === "—" ? "Unavailable" : raw;
}

export function positionSideLabel(side: unknown): string {
  const raw = String(side || "")
    .trim()
    .toUpperCase();
  if (raw === "BUY" || raw === "LONG") return "BUY";
  if (raw === "SELL" || raw === "SHORT") return "SELL";
  return raw || "—";
}

export function portfolioAccount(
  payload: Record<string, unknown>,
): Record<string, unknown> {
  const nested = payload.account;
  if (nested && typeof nested === "object") {
    return nested as Record<string, unknown>;
  }
  return payload;
}

export function accountHealth(input: {
  connection: ConnectionPresentation;
  robot: RobotDisplayState;
  liveCatalogue: boolean;
  positionsError: boolean;
  positionsLoaded: boolean;
  marginAvailable: boolean;
  accountUnavailable: boolean;
}): AccountHealthItem[] {
  const broker: AccountHealthItem = (() => {
    if (input.connection.state === "CONNECTED") {
      return {
        id: "broker",
        label: "Broker connection",
        state: "Healthy",
        detail: input.connection.label,
      };
    }
    if (
      input.connection.state === "CONNECTING" ||
      input.connection.state === "CATALOGUE_UNAVAILABLE"
    ) {
      return {
        id: "broker",
        label: "Broker connection",
        state: "Attention",
        detail: input.connection.label,
      };
    }
    if (
      input.connection.state === "BROKER_NOT_CONNECTED" ||
      input.connection.state === "ACCOUNT_SESSION_MISMATCH"
    ) {
      return {
        id: "broker",
        label: "Broker connection",
        state: "Blocked",
        detail: input.connection.label,
      };
    }
    return {
      id: "broker",
      label: "Broker connection",
      state: "Unavailable",
      detail: input.connection.label || "—",
    };
  })();

  const market: AccountHealthItem = (() => {
    if (
      input.connection.state === "BROKER_NOT_CONNECTED" ||
      input.connection.state === "ACCOUNT_SESSION_MISMATCH"
    ) {
      return {
        id: "market",
        label: "Market data",
        state: "Blocked",
        detail: input.connection.label,
      };
    }
    if (input.liveCatalogue) {
      return { id: "market", label: "Market data", state: "Healthy", detail: "LIVE_BROKER" };
    }
    if (input.connection.catalogueUnavailable) {
      return {
        id: "market",
        label: "Market data",
        state: "Unavailable",
        detail: "CATALOGUE UNAVAILABLE",
      };
    }
    return { id: "market", label: "Market data", state: "Unavailable", detail: "—" };
  })();

  const execution: AccountHealthItem = (() => {
    if (input.connection.state === "ACCOUNT_SESSION_MISMATCH") {
      return {
        id: "execution",
        label: "Execution readiness",
        state: "Blocked",
        detail: "ACCOUNT_SESSION_MISMATCH",
      };
    }
    if (input.connection.state === "BROKER_NOT_CONNECTED") {
      return {
        id: "execution",
        label: "Execution readiness",
        state: "Blocked",
        detail: "BROKER NOT CONNECTED",
      };
    }
    if (input.connection.connected && input.connection.ownership === "owned") {
      return {
        id: "execution",
        label: "Execution readiness",
        state: "Healthy",
        detail: "Owned session",
      };
    }
    if (input.connection.connected) {
      return {
        id: "execution",
        label: "Execution readiness",
        state: "Attention",
        detail: "Ownership unverified",
      };
    }
    return {
      id: "execution",
      label: "Execution readiness",
      state: "Unavailable",
      detail: "—",
    };
  })();

  const margin: AccountHealthItem = (() => {
    if (input.accountUnavailable || !input.marginAvailable) {
      return { id: "margin", label: "Margin", state: "Unavailable", detail: "—" };
    }
    if (!input.connection.connected) {
      return {
        id: "margin",
        label: "Margin",
        state: "Blocked",
        detail: "BROKER NOT CONNECTED",
      };
    }
    return { id: "margin", label: "Margin", state: "Healthy", detail: "Reported by broker" };
  })();

  const positions: AccountHealthItem = (() => {
    if (
      input.connection.state === "BROKER_NOT_CONNECTED" ||
      input.connection.state === "ACCOUNT_SESSION_MISMATCH"
    ) {
      return {
        id: "positions",
        label: "Positions",
        state: "Blocked",
        detail: input.connection.label,
      };
    }
    if (input.positionsError) {
      return {
        id: "positions",
        label: "Positions",
        state: "Unavailable",
        detail: "POSITIONS UNAVAILABLE",
      };
    }
    if (!input.positionsLoaded) {
      return { id: "positions", label: "Positions", state: "Unavailable", detail: "—" };
    }
    return {
      id: "positions",
      label: "Positions",
      state: "Healthy",
      detail: "Account positions loaded",
    };
  })();

  const robot: AccountHealthItem = (() => {
    if (input.robot === "RUNNING" || input.robot === "READY") {
      return { id: "robot", label: "Robot status", state: "Healthy", detail: input.robot };
    }
    if (input.robot === "PAUSED" || input.robot === "STOPPED") {
      return { id: "robot", label: "Robot status", state: "Attention", detail: input.robot };
    }
    return { id: "robot", label: "Robot status", state: "Blocked", detail: input.robot };
  })();

  return [broker, market, execution, margin, positions, robot];
}

export function periodPnl(
  deals: Record<string, unknown>[],
  sinceMs: number,
): string {
  if (!Array.isArray(deals)) return "—";
  let sum = 0;
  let counted = 0;
  for (const deal of deals) {
    const t = Date.parse(String(deal.time || deal.closed_at || deal.opened_at || ""));
    if (!Number.isFinite(t) || t < sinceMs) continue;
    const pnl = Number(deal.profit);
    if (!Number.isFinite(pnl)) continue;
    sum += pnl;
    counted += 1;
  }
  if (counted === 0) return "—";
  return String(sum);
}

export const CLOSED_TRADE_MIN_SAMPLE = 5;
export const INSUFFICIENT_SAMPLE = "INSUFFICIENT SAMPLE";

export type ClosedTradeStats = {
  status: "UNAVAILABLE" | "INSUFFICIENT_SAMPLE" | "READY";
  realized: string;
  sample: string;
  winRate: string;
  profitFactor: string;
  drawdown: string;
};

export function closedTradeStats(
  deals: Record<string, unknown>[],
  available: boolean,
): ClosedTradeStats {
  if (!available) {
    return {
      status: "UNAVAILABLE",
      realized: "—",
      sample: "—",
      winRate: "—",
      profitFactor: "—",
      drawdown: "—",
    };
  }
  const pnls: number[] = [];
  for (const deal of deals) {
    // Results only: skip position-opening deals (profit 0) and balance rows.
    const kind = String(deal.deal_type ?? "").trim().toLowerCase();
    if (kind === "entry_in" || kind === "in" || deal.entry === 0 || deal.entry === "0") continue;
    if (/^(balance|credit|deposit|withdrawal|bonus|correction)$/.test(kind)) continue;
    const pnl = Number(deal.profit);
    if (Number.isFinite(pnl)) pnls.push(pnl);
  }
  if (pnls.length === 0) {
    return {
      status: "INSUFFICIENT_SAMPLE",
      realized: INSUFFICIENT_SAMPLE,
      sample: INSUFFICIENT_SAMPLE,
      winRate: INSUFFICIENT_SAMPLE,
      profitFactor: INSUFFICIENT_SAMPLE,
      drawdown: INSUFFICIENT_SAMPLE,
    };
  }
  const realized = String(pnls.reduce((a, b) => a + b, 0));
  if (pnls.length < CLOSED_TRADE_MIN_SAMPLE) {
    return {
      status: "INSUFFICIENT_SAMPLE",
      realized,
      sample: String(pnls.length),
      winRate: INSUFFICIENT_SAMPLE,
      profitFactor: INSUFFICIENT_SAMPLE,
      drawdown: INSUFFICIENT_SAMPLE,
    };
  }
  const wins = pnls.filter((p) => p > 0);
  const losses = pnls.filter((p) => p < 0);
  const grossWin = wins.reduce((a, b) => a + b, 0);
  const grossLoss = Math.abs(losses.reduce((a, b) => a + b, 0));
  return {
    status: "READY",
    realized,
    sample: String(pnls.length),
    winRate: `${((wins.length / pnls.length) * 100).toFixed(1)}%`,
    profitFactor:
      grossLoss === 0 ? INSUFFICIENT_SAMPLE : (grossWin / grossLoss).toFixed(2),
    drawdown: INSUFFICIENT_SAMPLE,
  };
}

export function exposureUnavailableReason(): string {
  return "EXPOSURE DATA UNAVAILABLE";
}
