"use client";

import { useEffect, useId, useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import Link from "next/link";
import {
  Building2,
  Check,
  CheckCircle2,
  ChevronDown,
  Coins,
  Crown,
  Eye,
  EyeOff,
  Layers,
  Link2,
  Link2Off,
  Loader2,
  Lock,
  Pencil,
  RefreshCw,
  Search,
  Server,
  ShieldCheck,
  Unplug,
  UserRound,
  Wallet,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { SubscribeRequiredCard } from "@/components/billing/subscribe-required-card";
import { usePlanAccess } from "@/lib/billing/use-plan-access";
import { DemoTrialCard } from "@/components/growth/demo-trial-card";
import { growthApi } from "@/lib/growth/api";
import { BrokerLogo, Mt5BrandMark } from "@/components/broker/broker-logo";
import {
  billingApi,
  brokerConnectivityApi,
  mt5Api,
  marketUniverseApi,
  tradingSessionApi,
  weltradeApi,
} from "@/lib/api/endpoints";
import { ApiError } from "@/lib/api/client";
import { asList, asRecord, str } from "@/lib/desk";
import {
  MARKET_UNIVERSE_QUERY_KEY,
  SIGNAL_CENTER_QUERY_KEY,
  connectionLayerReasonMessage,
  ownershipBlockMessage,
  resolveBrokerConnectionLayers,
  resolveConnectionPresentation,
  researchDeskLiveTradingStatus,
  type ResearchDeskLiveTradingState,
  traderFacingErrorMessage,
} from "@/lib/trading/trader-ux";
import { useTradingSession } from "@/providers/trading-session-provider";
import { useAuth } from "@/providers/auth-provider";
import { canAccessIteOps } from "@/lib/auth/ite-ops-access";
import { cn } from "@/lib/utils";
import { isBrokerSessionUnknown } from "@/lib/broker/session-status";
import {
  MT5_BROKER_OPTIONS,
  type Mt5BrokerOption,
  type Mt5BrokerSlug,
  type Mt5ServerRow,
  brokerBySlug,
  classifyServerEnvironment,
  mapRegistryBrokers,
  matchBrokerByServer,
  serverRowsForBroker,
} from "@/lib/broker/mt5-broker-catalog";

type AccountType = "demo" | "live";

/** Plain words for the live trading state (the raw code stays in the ops desks). */
const LIVE_TRADING_TEXT: Record<ResearchDeskLiveTradingState, string> = {
  LIVE_TRADING_ENABLED: "On",
  LIVE_TRADING_PAUSED: "Paused",
  LIVE_TRADING_BLOCKED: "On, new orders held by a safety check",
  LIVE_TRADING_DISABLED: "Off",
  LIVE_TRADING_UNAVAILABLE: "Off until an account is connected",
};

function FieldShell({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex h-12 w-full items-center gap-2.5 rounded-xl border border-[color-mix(in_srgb,var(--accent)_22%,var(--border))] bg-[color-mix(in_srgb,var(--bg)_55%,transparent)] px-3 text-sm text-[var(--fg)] shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]",
        className,
      )}
    >
      {children}
    </div>
  );
}

/** Lightweight windowing for long MT5 server catalogues (no extra dependency). */
function useVirtualWindow(count: number, rowHeight: number, maxHeight: number) {
  const [scrollTop, setScrollTop] = useState(0);
  const visible = Math.ceil(maxHeight / rowHeight) + 4;
  const start = Math.max(0, Math.floor(scrollTop / rowHeight) - 2);
  const end = Math.min(count, start + visible);
  return {
    start,
    end,
    totalHeight: count * rowHeight,
    offsetY: start * rowHeight,
    onScroll: (e: React.UIEvent<HTMLElement>) => {
      setScrollTop((e.target as HTMLElement).scrollTop);
    },
  };
}

function BrokerSelect({
  value,
  options,
  onChange,
  disabled,
}: {
  value: Mt5BrokerSlug | null;
  options: readonly Mt5BrokerOption[];
  onChange: (broker: Mt5BrokerOption) => void;
  disabled?: boolean;
}) {
  const listId = useId();
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const rootRef = useRef<HTMLDivElement>(null);
  const selected =
    options.find((b) => b.slug === value) ??
    (value ? brokerBySlug(value) : undefined);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return options;
    return options.filter((b) => b.name.toLowerCase().includes(q));
  }, [query, options]);

  useEffect(() => {
    if (!open) return;
    setActiveIndex(0);
    const onDoc = (e: MouseEvent) => {
      if (!rootRef.current?.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDoc);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const pick = (broker: Mt5BrokerOption) => {
    onChange(broker);
    setOpen(false);
    setQuery("");
  };

  const onTriggerKeyDown = (e: React.KeyboardEvent) => {
    if (disabled) return;
    if (e.key === "ArrowDown" || e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      setOpen(true);
    }
  };

  const onListKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIndex((i) => Math.min(i + 1, Math.max(filtered.length - 1, 0)));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIndex((i) => Math.max(i - 1, 0));
    } else if (e.key === "Enter" && filtered[activeIndex]) {
      e.preventDefault();
      pick(filtered[activeIndex]);
    }
  };

  return (
    <div ref={rootRef} className="relative">
      <button
        type="button"
        disabled={disabled}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listId}
        onClick={() => setOpen((v) => !v)}
        onKeyDown={onTriggerKeyDown}
        className="w-full text-left"
      >
        <FieldShell
          className={cn(
            "h-14",
            open && "border-[var(--accent)] ring-1 ring-[var(--ring)]",
            selected &&
              "border-[color-mix(in_srgb,var(--accent)_36%,var(--border))]",
          )}
        >
          {selected ? (
            <BrokerLogo
              src={selected.logoSrc}
              name={selected.name}
              size={32}
              rounded="md"
            />
          ) : (
            <Building2
              className="h-5 w-5 shrink-0 text-[var(--fg-subtle)]"
              aria-hidden
            />
          )}
          <span
            className={cn(
              "min-w-0 flex-1 truncate text-[15px]",
              selected
                ? "font-medium text-[var(--fg)]"
                : "text-[var(--fg-subtle)]",
            )}
          >
            {selected ? selected.name : "Select a broker"}
          </span>
          <ChevronDown
            className={cn(
              "h-4 w-4 shrink-0 text-[var(--fg-subtle)] transition",
              open && "rotate-180",
            )}
            aria-hidden
          />
        </FieldShell>
      </button>

      {open ? (
        <div
          id={listId}
          role="listbox"
          tabIndex={-1}
          onKeyDown={onListKeyDown}
          className="absolute z-40 mt-2 w-full overflow-hidden rounded-xl border border-[color-mix(in_srgb,var(--accent)_28%,var(--border))] bg-[color-mix(in_srgb,#071528_96%,transparent)] shadow-[var(--shadow-elevated)] backdrop-blur-xl"
        >
          <div className="border-b border-[var(--border)] p-2">
            <label className="flex h-10 items-center gap-2 rounded-lg border border-[var(--border)] bg-[var(--bg)]/50 px-2.5">
              <Search
                className="h-3.5 w-3.5 text-[var(--fg-subtle)]"
                aria-hidden
              />
              <input
                autoFocus
                value={query}
                onChange={(e) => {
                  setQuery(e.target.value);
                  setActiveIndex(0);
                }}
                onKeyDown={onListKeyDown}
                placeholder="Search brokers…"
                aria-label="Search brokers"
                className="w-full bg-transparent text-sm outline-none placeholder:text-[var(--fg-subtle)]"
              />
            </label>
          </div>
          <ul className="max-h-[min(22rem,50vh)] overflow-y-auto py-1">
            {filtered.map((broker, index) => {
              const active = broker.slug === value;
              const focused = index === activeIndex;
              return (
                <li key={broker.slug}>
                  <button
                    type="button"
                    role="option"
                    aria-selected={active}
                    className={cn(
                      "flex w-full items-center gap-3 px-3 py-3 text-left text-sm transition hover:bg-[var(--accent-soft)] focus-visible:bg-[var(--accent-soft)] focus-visible:outline-none",
                      (active || focused) && "bg-[var(--accent-soft)]",
                    )}
                    onMouseEnter={() => setActiveIndex(index)}
                    onClick={() => pick(broker)}
                  >
                    <BrokerLogo
                      src={broker.logoSrc}
                      name={broker.name}
                      size={36}
                      rounded="md"
                    />
                    <span className="min-w-0 flex-1 truncate font-medium text-[var(--fg)]">
                      {broker.name}
                    </span>
                    {active ? (
                      <Check
                        className="h-4 w-4 shrink-0 text-[var(--accent)]"
                        aria-hidden
                      />
                    ) : (
                      <span className="w-4" aria-hidden />
                    )}
                  </button>
                </li>
              );
            })}
            {!filtered.length ? (
              <li className="px-3 py-4 text-center text-sm text-[var(--fg-muted)]">
                No brokers match that search.
              </li>
            ) : null}
          </ul>
        </div>
      ) : null}
    </div>
  );
}

function ServerSelect({
  value,
  options,
  brokerName,
  loading,
  onChange,
  disabled,
}: {
  value: string;
  options: readonly Mt5ServerRow[];
  brokerName?: string;
  loading?: boolean;
  onChange: (server: Mt5ServerRow) => void;
  disabled?: boolean;
}) {
  const listId = useId();
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const rootRef = useRef<HTMLDivElement>(null);
  const selected = options.find((s) => s.name === value);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return options;
    return options.filter((s) => s.name.toLowerCase().includes(q));
  }, [query, options]);

  useEffect(() => {
    if (!open) return;
    setActiveIndex(0);
    const onDoc = (e: MouseEvent) => {
      if (!rootRef.current?.contains(e.target as Node)) setOpen(false);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDoc);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  const pick = (row: Mt5ServerRow) => {
    onChange(row);
    setOpen(false);
    setQuery("");
  };

  const onTriggerKeyDown = (e: React.KeyboardEvent) => {
    if (disabled) return;
    if (e.key === "ArrowDown" || e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      setOpen(true);
    }
  };

  const onListKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIndex((i) => Math.min(i + 1, Math.max(filtered.length - 1, 0)));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIndex((i) => Math.max(i - 1, 0));
    } else if (e.key === "Enter" && filtered[activeIndex]) {
      e.preventDefault();
      pick(filtered[activeIndex]);
    }
  };

  const rowHeight = 44;
  const maxHeight = 320;
  const virt = useVirtualWindow(filtered.length, rowHeight, maxHeight);
  const useVirt = filtered.length > 60;
  const visibleRows = useVirt ? filtered.slice(virt.start, virt.end) : filtered;

  const placeholder = loading
    ? "Loading servers…"
    : options.length
      ? "Select MT5 server"
      : "Enter exact server below";

  return (
    <div ref={rootRef} className="relative">
      <button
        type="button"
        disabled={disabled || loading}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-controls={listId}
        onClick={() => setOpen((v) => !v)}
        onKeyDown={onTriggerKeyDown}
        className="w-full text-left disabled:cursor-not-allowed disabled:opacity-60"
      >
        <FieldShell
          className={cn(
            open && "border-[var(--accent)] ring-1 ring-[var(--ring)]",
          )}
        >
          {loading ? (
            <Loader2
              className="h-4 w-4 shrink-0 animate-spin text-[var(--accent)]"
              aria-hidden
            />
          ) : (
            <Server
              className="h-4 w-4 shrink-0 text-[var(--fg-subtle)]"
              aria-hidden
            />
          )}
          <span
            className={cn(
              "min-w-0 flex-1 truncate font-medium",
              selected ? "text-[var(--fg)]" : "text-[var(--fg-subtle)]",
            )}
          >
            {selected ? selected.name : placeholder}
          </span>
          <ChevronDown
            className={cn(
              "h-4 w-4 shrink-0 text-[var(--fg-subtle)] transition",
              open && "rotate-180",
            )}
            aria-hidden
          />
        </FieldShell>
      </button>

      {open ? (
        <div
          id={listId}
          role="listbox"
          tabIndex={-1}
          onKeyDown={onListKeyDown}
          className="absolute z-40 mt-2 w-full overflow-hidden rounded-xl border border-[color-mix(in_srgb,var(--accent)_28%,var(--border))] bg-[color-mix(in_srgb,#071528_96%,transparent)] shadow-[var(--shadow-elevated)] backdrop-blur-xl"
        >
          <div className="border-b border-[var(--border)] p-2">
            <label className="flex h-10 items-center gap-2 rounded-lg border border-[var(--border)] bg-[var(--bg)]/50 px-2.5">
              <Search
                className="h-3.5 w-3.5 text-[var(--fg-subtle)]"
                aria-hidden
              />
              <input
                autoFocus
                value={query}
                onChange={(e) => {
                  setQuery(e.target.value);
                  setActiveIndex(0);
                }}
                onKeyDown={onListKeyDown}
                placeholder="Search MT5 servers…"
                aria-label={`Search ${brokerName || "MT5"} servers`}
                className="w-full bg-transparent text-sm outline-none placeholder:text-[var(--fg-subtle)]"
              />
            </label>
          </div>
          <ul
            className="overflow-y-auto overscroll-contain py-1"
            style={{ maxHeight }}
            onScroll={useVirt ? virt.onScroll : undefined}
          >
            {filtered.length === 0 ? (
              <li className="px-3 py-4 text-center text-xs text-[var(--fg-subtle)]">
                {loading
                  ? "Loading MT5 servers…"
                  : "No matching servers. Paste the exact portal name below."}
              </li>
            ) : null}
            {useVirt ? (
              <li aria-hidden style={{ height: virt.offsetY }} />
            ) : null}
            {visibleRows.map((row, i) => {
              const index = useVirt ? virt.start + i : i;
              const active = row.name === value;
              const focused = index === activeIndex;
              return (
                <li key={row.name} style={{ height: rowHeight }}>
                  <button
                    type="button"
                    role="option"
                    aria-selected={active}
                    className={cn(
                      "flex h-full w-full items-center gap-2.5 px-3 text-left text-sm transition hover:bg-[var(--accent-soft)] focus-visible:bg-[var(--accent-soft)] focus-visible:outline-none",
                      (active || focused) && "bg-[var(--accent-soft)]",
                    )}
                    onMouseEnter={() => setActiveIndex(index)}
                    onClick={() => pick(row)}
                  >
                    <span className="min-w-0 flex-1 truncate font-medium text-[var(--fg)]">
                      {row.name}
                    </span>
                    {active ? (
                      <Check
                        className="h-4 w-4 shrink-0 text-[var(--accent)]"
                        aria-hidden
                      />
                    ) : null}
                  </button>
                </li>
              );
            })}
            {useVirt ? (
              <li
                aria-hidden
                style={{
                  height: Math.max(
                    0,
                    virt.totalHeight -
                      virt.offsetY -
                      visibleRows.length * rowHeight,
                  ),
                }}
              />
            ) : null}
          </ul>
        </div>
      ) : null}
    </div>
  );
}

/**
 * Broker Workspace — Connect MT5 Account UI.
 * Connection · ownership · reconnect. Balance/status from live session only.
 */
export function BrokerConfigWorkspace() {
  const qc = useQueryClient();
  const session = useTradingSession();
  const { user } = useAuth();
  const isOperator = canAccessIteOps(user);
  /** Customer accounts waiting for a dedicated worker terminal (never the shared gateway). */
  const [queuedForTerminal, setQueuedForTerminal] = useState(false);
  const { planRequired, loading: planLoading } = usePlanAccess();
  const trialQ = useQuery({
    queryKey: ["growth", "demo-trial"],
    queryFn: growthApi.trial,
    retry: false,
    staleTime: 30_000,
  });
  /**
   * No plan, but the free demo trial is open (or still loading / unknown):
   * they may connect a demo account. The server still enforces plan and
   * trial rules; only an ended or disabled trial asks for payment here.
   */
  const trialState = trialQ.data?.state;
  const trialOpen = planRequired && trialState !== "ended" && trialState !== "off";
  /** Customers without a plan (and no open trial) never see broker, gateway or terminal status. */
  const hideInternals = planRequired && !trialOpen;
  const subscribeCardRef = useRef<HTMLDivElement | null>(null);
  const queuedRef = useRef(false);
  useEffect(() => {
    queuedRef.current = queuedForTerminal;
  }, [queuedForTerminal]);

  const tradingSessionQ = useQuery({
    queryKey: ["trading-session"],
    queryFn: tradingSessionApi.session,
    staleTime: 10_000,
    refetchInterval: 15_000,
    retry: false,
  });

  const healthQ = useQuery({
    queryKey: ["weltrade-health"],
    queryFn: weltradeApi.health,
    staleTime: 10_000,
    refetchInterval: 12_000,
    retry: 2,
  });
  const mt5Q = useQuery({
    queryKey: ["mt5-status"],
    queryFn: mt5Api.status,
    staleTime: 10_000,
    refetchInterval: 12_000,
    retry: false,
  });
  const exposureQ = useQuery({
    queryKey: ["weltrade-exposure"],
    queryFn: weltradeApi.exposure,
    staleTime: 5_000,
    refetchInterval: 15_000,
    retry: false,
  });
  const profileQ = useQuery({
    queryKey: ["weltrade-profile"],
    queryFn: weltradeApi.profile,
    staleTime: 60_000,
    retry: false,
  });
  const registryQ = useQuery({
    queryKey: ["mt5-broker-registry"],
    queryFn: brokerConnectivityApi.mt5BrokerRegistry,
    staleTime: 60_000,
    retry: false,
  });

  const health = asRecord(healthQ.data);
  const mt5 = asRecord(mt5Q.data);
  const profile = asRecord(profileQ.data);
  const brokerOptions = useMemo(
    () => mapRegistryBrokers(asList(asRecord(registryQ.data).brokers)),
    [registryQ.data],
  );

  const tradingSnapEarly = asRecord(tradingSessionQ.data);
  const layersEarly = resolveBrokerConnectionLayers(tradingSnapEarly);
  const connectionEarly = resolveConnectionPresentation(tradingSnapEarly, {
    connecting: false,
  });
  // Connected badge = authenticated ownership, not merely a saved account row.
  const connected =
    layersEarly.authenticated &&
    connectionEarly.connected &&
    connectionEarly.ownership === "owned";
  const accountLinked = layersEarly.linked;
  const gatewayOnline = Boolean(
    health.gateway_online || health.gateway_reachable,
  );
  const gatewayMt5Attached = Boolean(
    health.mt5_connected || health.mt5_attached || mt5.connected,
  );

  const [brokerSlug, setBrokerSlug] = useState<Mt5BrokerSlug | null>(
    "weltrade",
  );
  const [accountType, setAccountType] = useState<AccountType>("live");
  const [server, setServer] = useState("Weltrade-Real");
  const [manualServer, setManualServer] = useState("");
  const [login, setLogin] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [passwordFieldKey, setPasswordFieldKey] = useState(0);
  const [terminalPath, setTerminalPath] = useState("");
  const [progress, setProgress] = useState<string | null>(null);
  const [confirmLeave, setConfirmLeave] = useState(false);
  /** Customer agrees that the robot also starts by itself on real money. */
  const [autoStartLive, setAutoStartLive] = useState(false);
  const [changingAccount, setChangingAccount] = useState(false);
  const [brokerSwitchEpoch, setBrokerSwitchEpoch] = useState(0);

  const selectedBroker =
    brokerOptions.find((b) => b.slug === brokerSlug) ??
    (brokerSlug ? brokerBySlug(brokerSlug) : undefined);

  const serversQ = useQuery({
    queryKey: ["mt5-servers", brokerSlug, brokerSwitchEpoch],
    queryFn: () => brokerConnectivityApi.mt5Servers(String(brokerSlug)),
    enabled: Boolean(brokerSlug),
    staleTime: 60_000,
    retry: false,
  });

  const parseServerRow = (item: unknown): Mt5ServerRow | null => {
    const row = asRecord(item);
    const name = str(row.name, "");
    if (!name) return null;
    const envRaw = str(row.environment, "").toLowerCase();
    const environment: Mt5ServerRow["environment"] =
      envRaw === "demo" ? "demo" : envRaw === "live" ? "live" : "unknown";
    return {
      name,
      environment,
      source: str(row.source, "unknown"),
      verified_at: row.verified_at ? String(row.verified_at) : null,
      confirmed: row.confirmed === true || Boolean(row.verified_at),
    };
  };

  const apiServerRows = useMemo(() => {
    return asList(asRecord(serversQ.data).servers)
      .map(parseServerRow)
      .filter((row): row is Mt5ServerRow => row !== null);
  }, [serversQ.data]);

  const candidateServerRows = useMemo(() => {
    return asList(asRecord(serversQ.data).candidate_servers)
      .map(parseServerRow)
      .filter((row): row is Mt5ServerRow => row !== null)
      .map((row) => ({ ...row, confirmed: false }));
  }, [serversQ.data]);

  const profileServerList = useMemo(() => {
    const servers = asRecord(asRecord(profile).servers);
    const live = Array.isArray(servers.live) ? (servers.live as string[]) : [];
    const demo = Array.isArray(servers.demo) ? (servers.demo as string[]) : [];
    return [...live, ...demo].map(String).filter(Boolean);
  }, [profile]);

  const allServerRows = useMemo(
    () =>
      serverRowsForBroker(
        selectedBroker,
        selectedBroker?.slug === "weltrade" ? profileServerList : undefined,
        serversQ.isSuccess || apiServerRows.length ? apiServerRows : undefined,
        candidateServerRows,
      ),
    [
      selectedBroker,
      profileServerList,
      apiServerRows,
      candidateServerRows,
      serversQ.isSuccess,
    ],
  );

  // Customer-facing list: every genuine discovered server is selectable (no
  // LIVE/DEMO filter, no Confirmed/Candidate gate). Environment still resolved
  // internally from the selected name / MT5 metadata after auth.
  const serverRows = allServerRows;

  const effectiveServer = (manualServer.trim() || server).trim();
  const selectedServerRow =
    allServerRows.find((row) => row.name === effectiveServer) ?? null;
  const serverEnvironment = selectedServerRow
    ? selectedServerRow.environment
    : classifyServerEnvironment(effectiveServer);
  // Prefer server-name environment; otherwise keep internal LIVE default.
  const accountTypeResolved: AccountType =
    serverEnvironment === "demo" || serverEnvironment === "live"
      ? serverEnvironment
      : accountType;
  // Not ticked = nothing sent: a demo starts by itself, real money waits for Start.
  const autoStartAnswer =
    accountTypeResolved === "live" && autoStartLive ? true : undefined;

  useEffect(() => {
    if (serversQ.isFetching) return;
    if (!serverRows.length) {
      if (server) setServer("");
      return;
    }
    if (server && serverRows.some((row) => row.name === server)) {
      const row = serverRows.find((r) => r.name === server);
      if (row && (row.environment === "demo" || row.environment === "live")) {
        setAccountType(row.environment);
      }
      return;
    }
    // Stale or cleared after broker switch — do not keep another broker's server.
    if (server) setServer("");
  }, [serverRows, serversQ.isFetching, server]);

  useEffect(() => {
    const liveLogin = str(mt5.login || session.login);
    if (liveLogin && liveLogin !== "—" && !login) setLogin(liveLogin);
    const liveServer = str(mt5.server || session.server);
    if (liveServer && liveServer !== "—") {
      setServer(liveServer);
      const matched = matchBrokerByServer(liveServer);
      if (matched) setBrokerSlug(matched.slug);
      const env = classifyServerEnvironment(liveServer);
      if (env === "demo" || env === "live") setAccountType(env);
    }
    if (session.connected) setPassword("");
  }, [
    mt5.login,
    mt5.server,
    session.login,
    session.server,
    session.connected,
    login,
  ]);

  const refresh = async () => {
    await session.invalidateAll();
    await Promise.all([healthQ.refetch(), mt5Q.refetch(), exposureQ.refetch()]);
  };

  const refreshOwnedCatalogue = async () => {
    try {
      await marketUniverseApi.refresh();
    } catch {
      /* catalogue remains unverified — never invent LIVE_BROKER */
    }
    await qc.invalidateQueries({ queryKey: MARKET_UNIVERSE_QUERY_KEY });
    await qc.invalidateQueries({ queryKey: SIGNAL_CENTER_QUERY_KEY });
  };

  const clearPasswordField = () => {
    setPassword("");
    setPasswordFieldKey((key) => key + 1);
    setShowPassword(false);
  };

  useEffect(() => {
    let cancelled = false;
    const run = async () => {
      try {
        const meta = await weltradeApi.runtimeProfile();
        const profileRow = asRecord(meta.profile);
        if (!profileRow.login) return;
        if (!cancelled && !login) setLogin(String(profileRow.login));
        if (!cancelled && profileRow.server) {
          const srv = String(profileRow.server);
          setServer(srv);
          const env = classifyServerEnvironment(srv);
          if (env === "demo" || env === "live") setAccountType(env);
          const matched = matchBrokerByServer(srv);
          if (matched) setBrokerSlug(matched.slug);
        }
        if (!cancelled && profileRow.terminal_path) {
          setTerminalPath(String(profileRow.terminal_path));
        }
        const assignment = str(profileRow.assignment, "");
        if (!cancelled) {
          setQueuedForTerminal(assignment === "pending_terminal");
        }
        // Only the owner/admin may restore the shared platform terminal session.
        // Customers keep vault selection only; workers assign a dedicated terminal.
        if (isOperator && !connected) {
          await weltradeApi.restoreProfile();
          if (!cancelled) await refresh();
        }
      } catch {
        /* no profile or restore unavailable — user can connect manually */
      }
    };
    void run();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- one-shot hydrate on mount
  }, []);

  const connectMut = useMutation({
    mutationFn: weltradeApi.connect,
    onMutate: () => {
      clearPasswordField();
      setProgress("Validating → Authenticating…");
    },
    onSuccess: async (data) => {
      clearPasswordField();
      if (str(asRecord(data).state, "") === "QUEUED_FOR_TERMINAL") {
        // Customer accounts are verified by a real MT5 login on their own
        // QuantForg terminal; the panel below shows connected / rejected.
        setQueuedForTerminal(true);
        setChangingAccount(false);
        setProgress(null);
        await qc.invalidateQueries({ queryKey: ["broker-connect-status"] });
        return;
      }
      setQueuedForTerminal(false);
      setProgress("Synchronizing…");
      const body = asRecord(asRecord(data).dashboard);
      if (Object.keys(body).length > 0) {
        qc.setQueryData(["weltrade-dashboard"], body);
      }
      await qc.invalidateQueries({ queryKey: ["trading-session"] });
      await refresh();
      await refreshOwnedCatalogue();
      const snap = asRecord(qc.getQueryData(["trading-session"]));
      const post = resolveBrokerConnectionLayers(snap);
      if (post.authenticated) {
        toast.success("Connected");
      } else {
        toast.message("Account linked — authentication not confirmed yet");
      }
      setChangingAccount(false);
      setProgress(null);
    },
    onError: (e) => {
      clearPasswordField();
      setProgress(null);
      toast.error(
        e instanceof ApiError
          ? traderFacingErrorMessage(e)
          : "Connection failed",
      );
    },
  });

  const disconnectMut = useMutation({
    mutationFn: weltradeApi.disconnect,
    onSuccess: async (data) => {
      const state = str(asRecord(data).state, "");
      toast.success(
        state === "DISCONNECTED"
          ? "Broker account disconnected from QuantForg"
          : "Disconnected",
      );
      setQueuedForTerminal(false);
      setChangingAccount(false);
      await qc.invalidateQueries({ queryKey: ["broker-connect-status"] });
      await refresh();
      await qc.invalidateQueries({ queryKey: MARKET_UNIVERSE_QUERY_KEY });
    },
    onError: (e) =>
      toast.error(
        e instanceof ApiError
          ? traderFacingErrorMessage(e)
          : "Disconnect failed",
      ),
  });

  const saveMut = useMutation({
    mutationFn: async () => {
      const loginNum = Number(login);
      if (!Number.isFinite(loginNum) || loginNum <= 0) {
        throw new Error("Enter a valid login");
      }
      if (!effectiveServer) {
        throw new Error("Enter the exact MT5 server from your broker portal.");
      }
      if (!selectedBroker) {
        throw new Error("Select a broker");
      }
      const submittedPassword = password;
      clearPasswordField();
      return weltradeApi.connect({
        login: loginNum,
        password: submittedPassword || undefined,
        server: effectiveServer,
        account_type: accountTypeResolved,
        broker_slug: selectedBroker.slug,
        prefer_attach: true,
        path: terminalPath || undefined,
        remember_on_gateway: true,
        confirm_leave_exposure: confirmLeave,
        auto_start: autoStartAnswer,
      });
    },
    onMutate: () => {
      setProgress("Validating → Authenticating…");
    },
    onSuccess: async (data) => {
      clearPasswordField();
      if (str(asRecord(data).state, "") === "QUEUED_FOR_TERMINAL") {
        setQueuedForTerminal(true);
        toast.success(str(asRecord(data).message, "Account saved"));
        setChangingAccount(false);
        setProgress(null);
        return;
      }
      setQueuedForTerminal(false);
      setProgress("Synchronizing…");
      await refresh();
      await refreshOwnedCatalogue();
      const snap = asRecord(qc.getQueryData(["trading-session"]));
      const post = resolveBrokerConnectionLayers(snap);
      if (post.authenticated) {
        toast.success("Connected");
      } else {
        toast.message("Account linked — authentication not confirmed yet");
      }
      setChangingAccount(false);
      setProgress(null);
    },
    onError: (e) => {
      clearPasswordField();
      setProgress(null);
      toast.error(
        e instanceof ApiError
          ? traderFacingErrorMessage(e)
          : e instanceof Error
            ? traderFacingErrorMessage({ message: e.message })
            : "Connection failed",
      );
    },
  });

  const requestBusy =
    connectMut.isPending || disconnectMut.isPending || saveMut.isPending;

  const onConnect = () => {
    if (planLoading) {
      toast.message("Checking your plan…", { description: "Try again in a moment." });
      return;
    }
    if (hideInternals) {
      toast.message("Subscription required", {
        description: "Subscribe to connect your broker and activate the robot.",
      });
      subscribeCardRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
      subscribeCardRef.current?.focus({ preventScroll: true });
      return;
    }
    if (!selectedBroker) {
      toast.error("Select a broker");
      return;
    }
    if (!effectiveServer) {
      toast.error(
        serversQ.isError
          ? "Server catalogue unavailable. Enter the exact MT5 server from your broker portal."
          : "Select or enter the exact MT5 server for your account",
      );
      return;
    }
    const matched = matchBrokerByServer(effectiveServer);
    if (matched && matched.slug !== selectedBroker.slug) {
      toast.error(
        `Server belongs to ${matched.name}, not ${selectedBroker.name}. Never borrow another broker's server.`,
      );
      return;
    }
    // Environment is resolved from the selected/pasted server name (and finally
    // from MT5 account metadata). No customer-facing LIVE/DEMO toggle.
    const loginNum = Number(login);
    if ((!Number.isFinite(loginNum) || loginNum <= 0) && !password) {
      // Passwordless claim / shared-terminal restore is owner-only.
      if (!isOperator) {
        toast.error("Enter your MT5 login and master password to connect.");
        return;
      }
      void (async () => {
        setProgress("Verifying ownership…");
        try {
          await weltradeApi.claim();
          toast.success("Account ownership verified");
          await refresh();
          return;
        } catch {
          /* claim refused — try the persisted account next */
        }
        setProgress("Reconnecting…");
        try {
          await weltradeApi.reconnect();
          toast.success("Broker reconnected");
          await refresh();
        } catch (e) {
          try {
            await weltradeApi.restoreProfile();
            toast.success("Broker restored from secure profile");
            await refresh();
          } catch {
            toast.error(
              e instanceof ApiError
                ? traderFacingErrorMessage(e)
                : "Connection failed",
            );
          }
        } finally {
          setProgress(null);
        }
      })();
      return;
    }
    if (!Number.isFinite(loginNum) || loginNum <= 0) {
      toast.error("Enter a valid login");
      return;
    }
    if (!password) {
      toast.error("Enter your MT5 master (trading) password");
      return;
    }
    connectMut.mutate({
      login: loginNum,
      password,
      server: effectiveServer,
      account_type: accountTypeResolved,
      broker_slug: selectedBroker.slug,
      prefer_attach: true,
      path: terminalPath || undefined,
      remember_on_gateway: true,
      confirm_leave_exposure: confirmLeave,
      auto_start: autoStartAnswer,
    });
  };

  const claimMut = useMutation({
    mutationFn: weltradeApi.claim,
    onMutate: () => setProgress("Verifying ownership…"),
    onSuccess: async () => {
      toast.success("Account ownership verified");
      setChangingAccount(false);
      await qc.invalidateQueries({ queryKey: ["trading-session"] });
      await refresh();
      setProgress(null);
    },
    onError: (e) => {
      setProgress(null);
      toast.error(
        e instanceof ApiError
          ? traderFacingErrorMessage(e)
          : "Connection failed",
      );
    },
  });

  const busy = requestBusy || claimMut.isPending;
  const tradingSnap = tradingSnapEarly;
  const connectionView = resolveConnectionPresentation(tradingSnap, {
    connecting: Boolean(progress) || busy,
  });
  const uxState = str(
    tradingSnap.ux_state,
    connected ? "CONNECTED" : "NO_BROKER",
  );
  // Unknown is not disconnected: while the session status is loading or the
  // request failed (e.g. the trading terminal is slow), never show the
  // Connect form as if the account were gone (17 Nov 2026).
  const sessionUnknown = isBrokerSessionUnknown({
    hasData: tradingSessionQ.data !== undefined,
    isLoading: tradingSessionQ.isLoading,
    isError: tradingSessionQ.isError,
    changingAccount,
  });
  // Live verdict of the last connect, shared with BrokerVerificationPanel.
  const connectStatusQ = useQuery({
    queryKey: ["broker-connect-status"],
    queryFn: () => weltradeApi.connectStatus(),
    refetchInterval: (query) => {
      const st = str(asRecord(query.state.data).state, "");
      return st === "verifying" || queuedRef.current ? 1500 : false;
    },
    staleTime: 0,
  });
  const connectState = str(asRecord(connectStatusQ.data).state, "");
  const subscribeTitle =
    trialState === "ended"
      ? "Your free 3-day trial has ended"
      : accountLinked || connectState === "verifying" || connectState === "connected"
        ? "Your broker account is received"
        : "Subscription required";
  const verifyState = str(asRecord(connectStatusQ.data).state, "");
  const verifying =
    verifyState === "verifying" ||
    (queuedForTerminal && verifyState !== "connected" && verifyState !== "rejected");
  // MT5 just accepted the account; the account card follows in a moment.
  const justConnected =
    !isOperator && verifyState === "connected" && !(connected || accountLinked);
  const showConnectForm =
    !sessionUnknown &&
    (!justConnected || changingAccount) &&
    (!(connected || accountLinked) ||
      uxState === "SESSION_MISMATCH" ||
      changingAccount);
  const showAccountCard =
    !hideInternals &&
    !sessionUnknown &&
    !verifying &&
    (connected || accountLinked) &&
    !showConnectForm;
  const prevVerifyState = useRef(verifyState);
  useEffect(() => {
    const prev = prevVerifyState.current;
    prevVerifyState.current = verifyState;
    if (prev === verifyState) return;
    if (verifyState === "connected") {
      // Broker accepted the login: pull fresh account, balance and robot state now.
      setQueuedForTerminal(false);
      setChangingAccount(false);
      if (prev === "verifying") toast.success("Broker connected");
      void Promise.all([
        qc.invalidateQueries({ queryKey: ["trading-session"] }),
        qc.invalidateQueries({ queryKey: ["weltrade-dashboard"] }),
        qc.invalidateQueries({ queryKey: ["weltrade-health"] }),
        qc.invalidateQueries({ queryKey: ["weltrade-profile"] }),
        qc.invalidateQueries({ queryKey: ["mt5-status"] }),
      ]);
    } else if (verifyState === "rejected") {
      setQueuedForTerminal(false);
    }
  }, [verifyState, qc]);
  const exposure = asRecord(exposureQ.data);
  const exposureOpen = Number(exposure.open_positions ?? 0);
  const exposurePending = Number(exposure.pending_orders ?? 0);
  const exposureSymbols = Array.isArray(exposure.symbols)
    ? exposure.symbols.map((item) => String(item)).filter(Boolean)
    : [];
  const exposureNeedsConfirm =
    exposureQ.isSuccess && (exposureOpen > 0 || exposurePending > 0);

  const liveTradingHint = researchDeskLiveTradingStatus(
    connectionView,
    tradingSnap.trading,
    {
      liveTradingState: tradingSnap.live_trading_state,
      ordersMaySubmit: tradingSnap.orders_may_submit,
      liveAuthorization: tradingSnap.live_authorization,
    },
  );
  // MT5's own answer first: the server picker may still show another server.
  const reportedMode = str(tradingSnap.account_mode, "").toLowerCase();
  const isLiveAccount = !isOperator && reportedMode
    ? reportedMode === "live"
    : classifyServerEnvironment(
      str(connectionView.server || server, "Weltrade-Real"),
      selectedServerRow,
    ) === "live";

  // The connect form renders while the session is still unknown (slow or
  // failed status call); the password must render with it, or the customer
  // sees a login box with no password box and cannot connect.
  const showPasswordField =
    (showConnectForm || sessionUnknown) && !connectMut.isPending && !saveMut.isPending;

  const onReconnect = () => {
    void (async () => {
      setProgress("Reconnecting…");
      try {
        const data = await weltradeApi.reconnect();
        const state = str(asRecord(data).state, "");
        if (state === "QUEUED_FOR_TERMINAL") {
          setQueuedForTerminal(true);
          toast.success(
            str(
              asRecord(data).message,
              "Account requeued for a QuantForg trading terminal",
            ),
          );
        } else {
          setQueuedForTerminal(false);
          toast.success("Broker reconnected");
        }
        await refresh();
      } catch (e) {
        // Customers without a stored password must use Change account.
        if (
          e instanceof ApiError &&
          /password|Connect an MT5|reconnect/i.test(e.message)
        ) {
          setChangingAccount(true);
        }
        toast.error(
          e instanceof ApiError
            ? traderFacingErrorMessage(e)
            : "Connection failed",
        );
      } finally {
        setProgress(null);
      }
    })();
  };

  const connectedBroker =
    matchBrokerByServer(str(connectionView.server || server)) ||
    selectedBroker ||
    brokerBySlug("weltrade");

  const balanceDisplay =
    session.balance && session.balance !== "—"
      ? String(session.balance).replace(/^\$/, "")
      : moneyText(tradingSnap.balance);
  const equityDisplay =
    session.equity && session.equity !== "—"
      ? String(session.equity).replace(/^\$/, "")
      : moneyText(tradingSnap.equity);
  const currencyDisplay = str(tradingSnap.currency, "USD");
  const loginDisplay = connectionView.maskedLogin || login || "—";
  const layers = resolveBrokerConnectionLayers(tradingSnap);
  const tradingEnabled = layers.tradingPermitted;
  const connectionActive =
    layers.authenticated &&
    layers.synced &&
    // The shared gateway only matters for the platform's own account.
    (!isOperator || gatewayOnline || gatewayMt5Attached);
  const robotState = str(tradingSnap.robot, "Stopped");
  const robotLabel =
    robotState === "Running" ? "On" : robotState === "Paused" ? "Paused" : "Off";
  const dataSyncLabel = layers.synced
    ? "Synchronized"
    : layers.authenticated
      ? "Sync incomplete"
      : accountLinked
        ? "Idle"
        : "—";
  const lastSyncDisplay = connectionView.lastVerified
    ? new Date(connectionView.lastVerified).toLocaleString()
    : "—";
  const blockedReasons = layers.notReadyReasons
    .map((r) => connectionLayerReasonMessage(r))
    .filter(Boolean);
  const statusHeadline = layers.authenticated
    ? "MT5 Account Connected"
    : accountLinked
      ? "MT5 Account Linked"
      : "MT5 Account Not Connected";
  const statusSubline = layers.authenticated
    ? !isOperator
      ? layers.tradingPermitted
        ? "The robot is on. It opens trades by itself when the market gives a setup."
        : "Your account is ready. Press Start in Robot control to let the robot trade it."
      : layers.tradingPermitted
      ? "Authenticated and trading permitted."
      : "Authenticated. Trading permission is separate from connection."
    : accountLinked
      ? "Credentials saved, but broker authentication is not confirmed."
      : "Connect an MT5 account to QuantForg.";
  const statusBadgeLabel = layers.authenticated
    ? "Connected"
    : accountLinked
      ? "Linked"
      : "Offline";
  const statusBadgeOk = layers.authenticated;

  const onBrokerPicked = (broker: Mt5BrokerOption) => {
    setBrokerSlug(broker.slug);
    setServer("");
    setManualServer("");
    setAccountType("live");
    setBrokerSwitchEpoch((n) => n + 1);
  };

  const onServerPicked = (row: Mt5ServerRow) => {
    setServer(row.name);
    setManualServer("");
    if (row.environment === "demo" || row.environment === "live") {
      setAccountType(row.environment);
    }
  };

  const serversLoading =
    Boolean(brokerSlug) && (serversQ.isLoading || serversQ.isFetching);
  const ownershipAttachOnly = Boolean(
    gatewayMt5Attached && !connected && !login.trim() && !password,
  );
  const connectBlocked =
    busy ||
    serversLoading ||
    (!ownershipAttachOnly && (!effectiveServer || !login));

  return (
    <div className="qf-desk mx-auto flex w-full min-w-0 max-w-5xl flex-col px-1 py-2 sm:px-0 sm:py-4">
      <article
        className={cn(
          "w-full overflow-visible rounded-[var(--radius-os)] border border-[var(--border)]",
          "bg-[var(--surface)] shadow-[var(--shadow-card)]",
          "px-4 py-6 sm:px-8 sm:py-8",
        )}
      >
        <header className="mb-7 flex flex-col items-center text-center">
          <Mt5BrandMark size={78} className="mb-4" />
          <p className="mb-1 text-[11px] font-semibold uppercase tracking-[0.16em] text-[var(--accent)]">
            Broker Accounts
          </p>
          <h1 className="text-[1.65rem] font-semibold tracking-tight text-[var(--fg)] sm:text-[1.85rem]">
            {showAccountCard && !isOperator ? "Your MT5 Account" : "Connect MT5 Account"}
          </h1>
          <p className="mt-2 max-w-lg text-sm text-[var(--fg-muted)]">
            {showAccountCard && !isOperator
              ? "Connected to your broker. The numbers below update by themselves."
              : hideInternals
              ? "One active MetaTrader 5 account per user. Choose your broker and server, then subscribe to activate the robot."
              : "One active MetaTrader 5 account per user. Choose your broker and server, then sign in with your MT5 login."}
          </p>
        </header>

        {hideInternals ? (
          <SubscribeRequiredCard ref={subscribeCardRef} title={subscribeTitle} className="mb-6" />
        ) : null}

        {trialOpen ? (
          <div
            role="note"
            data-testid="broker-trial-note"
            className="mb-5 rounded-2xl border border-[color-mix(in_srgb,var(--accent)_35%,var(--border))] bg-[var(--accent-soft)] px-4 py-3 text-center text-sm text-[var(--fg)]"
          >
            {trialState === "active" ? (
              <>
                <span className="font-semibold">Free trial active.</span> The robot trades your MT5{" "}
                <span className="font-semibold">demo</span> account until{" "}
                {trialQ.data?.expires_at
                  ? new Date(trialQ.data.expires_at).toLocaleString(undefined, {
                      day: "numeric",
                      month: "short",
                      hour: "2-digit",
                      minute: "2-digit",
                    })
                  : "the trial ends"}
                . Live accounts need a plan.
              </>
            ) : (
              <>
                <span className="font-semibold">Free for {trialQ.data?.days ?? 3} days.</span> Connect an MT5{" "}
                <span className="font-semibold">demo</span> account; when MT5 accepts it, the trial
                begins and the robot starts. Live accounts need a plan.
              </>
            )}
          </div>
        ) : null}

        {hideInternals ? null : <BrokerSubscribeNotice trialOpen={trialOpen} />}

        {!layers.authenticated ? (
          <BrokerVerificationPanel
            active={queuedForTerminal}
            onRetry={() => {
              setQueuedForTerminal(false);
              setChangingAccount(true);
            }}
            onCancel={() => disconnectMut.mutate()}
            cancelling={disconnectMut.isPending}
            planRequired={hideInternals}
          />
        ) : null}

        {sessionUnknown && !hideInternals ? (
          <div
            role="status"
            aria-live="polite"
            data-testid="broker-session-unknown"
            className="mb-4 rounded-2xl border border-[var(--border)] bg-[color-mix(in_srgb,var(--surface)_60%,transparent)] px-4 py-5 text-center sm:px-5"
          >
            {tradingSessionQ.isError ? (
              <>
                <p className="text-sm font-semibold text-[var(--fg)]">
                  We can&apos;t check your broker connection right now
                </p>
                <p className="mt-1 text-sm text-[var(--fg-muted)]">
                  Your broker connection is not answering. This does not mean
                  your account is disconnected. Try again in a moment.
                </p>
                <Button
                  type="button"
                  variant="outline"
                  className="mt-4"
                  onClick={() => void tradingSessionQ.refetch()}
                  disabled={tradingSessionQ.isFetching}
                >
                  {tradingSessionQ.isFetching ? "Checking…" : "Retry"}
                </Button>
              </>
            ) : (
              <p className="text-sm text-[var(--fg-muted)]">
                Checking your broker connection…
              </p>
            )}
          </div>
        ) : null}

        {justConnected && !changingAccount && !hideInternals ? (
          <p
            role="status"
            aria-live="polite"
            className="flex items-center justify-center gap-2 py-6 text-sm text-[var(--fg-muted)]"
          >
            <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
            Connected. Loading your balance…
          </p>
        ) : !hideInternals && (sessionUnknown || verifying) ? null : showAccountCard ? (
          <div className="space-y-4">
            <div className="relative overflow-hidden rounded-2xl border border-[var(--border)] bg-[color-mix(in_srgb,var(--surface)_60%,transparent)] px-4 py-4 sm:px-5">
              <span
                className={cn(
                  "absolute right-3 top-3 inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold",
                  statusBadgeOk
                    ? "border-[color-mix(in_srgb,var(--success)_40%,var(--border))] bg-[color-mix(in_srgb,var(--success)_12%,transparent)] text-[var(--success)]"
                    : "border-[var(--border)] bg-[color-mix(in_srgb,var(--surface)_80%,transparent)] text-[var(--fg-muted)]",
                )}
              >
                <span
                  className={cn(
                    "h-1.5 w-1.5 rounded-full",
                    statusBadgeOk
                      ? "bg-[var(--success)]"
                      : "bg-[var(--fg-subtle)]",
                  )}
                  aria-hidden
                />
                {statusBadgeLabel}
              </span>
              <div className="flex items-start gap-3 pr-24">
                <span
                  className={cn(
                    "inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-full border",
                    statusBadgeOk
                      ? "border-[color-mix(in_srgb,var(--success)_35%,var(--border))] bg-[color-mix(in_srgb,var(--success)_10%,transparent)] text-[var(--success)]"
                      : "border-[var(--border)] bg-[color-mix(in_srgb,var(--bg)_40%,transparent)] text-[var(--fg-muted)]",
                  )}
                >
                  <CheckCircle2 className="h-5 w-5" aria-hidden />
                </span>
                <div>
                  <p className="text-base font-semibold text-[var(--fg)]">
                    {statusHeadline}
                  </p>
                  <p className="mt-0.5 text-sm text-[var(--fg-muted)]">
                    {statusSubline}
                  </p>
                  {blockedReasons.length > 0 ? (
                    <p className="mt-1.5 text-xs text-[var(--fg-muted)]">
                      {blockedReasons.join(" · ")}
                    </p>
                  ) : null}
                </div>
              </div>
            </div>

            {/* 12 account cards: 6 rows x 2 on phones, 4 x 3 from sm. */}
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 sm:gap-2.5">
            <div className="contents">
              {(
                [
                  {
                    label: "Broker",
                    value: connectedBroker?.name || "MT5",
                    icon: connectedBroker ? (
                      <BrokerLogo
                        src={connectedBroker.logoSrc}
                        name={connectedBroker.name}
                        size={24}
                        rounded="full"
                      />
                    ) : (
                      <Building2
                        className="h-4 w-4 text-[var(--fg-subtle)]"
                        aria-hidden
                      />
                    ),
                  },
                  {
                    label: "Server",
                    value: connectionView.server || "—",
                    icon: (
                      <Server
                        className="h-4 w-4 text-[var(--fg-subtle)]"
                        aria-hidden
                      />
                    ),
                  },
                  {
                    label: "MT5 Login",
                    value: loginDisplay,
                    icon: (
                      <UserRound
                        className="h-4 w-4 text-[var(--fg-subtle)]"
                        aria-hidden
                      />
                    ),
                  },
                  {
                    label: "Account Balance",
                    value: balanceDisplay,
                    icon: (
                      <Wallet
                        className="h-4 w-4 text-[var(--fg-subtle)]"
                        aria-hidden
                      />
                    ),
                  },
                  {
                    label: "Equity",
                    value: equityDisplay,
                    icon: (
                      <Coins
                        className="h-4 w-4 text-[var(--fg-subtle)]"
                        aria-hidden
                      />
                    ),
                  },
                  {
                    label: "Account Type",
                    value: isLiveAccount ? "Real / Live" : "Demo",
                    icon: (
                      <Layers
                        className="h-4 w-4 text-[var(--fg-subtle)]"
                        aria-hidden
                      />
                    ),
                  },
                  {
                    label: "Currency",
                    value: currencyDisplay,
                    icon: (
                      <Coins
                        className="h-4 w-4 text-[var(--fg-subtle)]"
                        aria-hidden
                      />
                    ),
                  },
                  {
                    label: "Last sync",
                    value: lastSyncDisplay,
                    icon: (
                      <RefreshCw
                        className="h-4 w-4 text-[var(--fg-subtle)]"
                        aria-hidden
                      />
                    ),
                  },
                  {
                    label: isOperator ? "Ownership" : "Open trades",
                    value: !isOperator
                      ? str(tradingSnap.open_positions, "0")
                      : layers.authenticated
                      ? "Owned session"
                      : accountLinked
                        ? "Linked · verify auth"
                        : "Not connected",
                    icon: (
                      <ShieldCheck
                        className="h-4 w-4 text-[var(--fg-subtle)]"
                        aria-hidden
                      />
                    ),
                  },
                ] as const
              ).map((cell) => (
                <div
                  key={cell.label}
                  className="min-w-0 rounded-xl border border-[var(--border)] bg-[color-mix(in_srgb,var(--bg)_40%,transparent)] px-3 py-2.5 sm:px-3.5 sm:py-3"
                >
                  <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--fg-subtle)]">
                    {cell.label}
                  </p>
                  <div className="mt-2 flex min-w-0 items-center gap-2.5">
                    {cell.icon}
                    <span className="min-w-0 break-words text-sm font-medium text-[var(--fg)]">
                      {cell.value}
                    </span>
                  </div>
                </div>
              ))}
            </div>

            <div className="contents">
              {(
                [
                  {
                    label: "Connection",
                    value: connectionActive
                      ? "Active"
                      : layers.authenticated
                        ? "Degraded"
                        : accountLinked
                          ? "Linked"
                          : "Offline",
                    ok: connectionActive,
                  },
                  {
                    label: isOperator ? "Trading Permission" : "Robot",
                    value: !isOperator
                      ? robotLabel
                      : tradingEnabled
                        ? "Enabled"
                        : LIVE_TRADING_TEXT[liveTradingHint.state],
                    ok: tradingEnabled,
                  },
                  {
                    label: "Data Sync",
                    value: dataSyncLabel,
                    ok: layers.synced,
                  },
                ] as const
              ).map((row) => (
                <div
                  key={row.label}
                  className="min-w-0 rounded-xl border border-[var(--border)] bg-[color-mix(in_srgb,var(--bg)_40%,transparent)] px-3 py-2.5 sm:px-3.5 sm:py-3"
                >
                  <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--fg-subtle)]">
                    {row.label}
                  </p>
                  <div className="mt-2 flex items-center gap-2 text-sm font-medium">
                    {row.ok ? (
                      <CheckCircle2
                        className="h-4 w-4 shrink-0 text-[var(--success)]"
                        aria-hidden
                      />
                    ) : (
                      <span
                        className="inline-block h-2 w-2 shrink-0 rounded-full bg-[var(--fg-subtle)]"
                        aria-hidden
                      />
                    )}
                    <span
                      className={
                        row.ok ? "text-[var(--fg)]" : "text-[var(--fg-muted)]"
                      }
                    >
                      {row.value}
                    </span>
                  </div>
                </div>
              ))}
            </div>
            </div>

            {isOperator ? (
              <p className="text-xs text-[var(--fg-subtle)]">
                Live trading: {LIVE_TRADING_TEXT[liveTradingHint.state]}
                {ownershipBlockMessage(tradingSnap.ownership_block_reason)
                  ? ` · ${ownershipBlockMessage(tradingSnap.ownership_block_reason)}`
                  : ""}
              </p>
            ) : (
              <Button asChild className="h-11 w-full">
                <Link href="/robot-control-center">Open Robot control</Link>
              </Button>
            )}

            <div className="grid gap-2.5 sm:grid-cols-3">
              <Button
                variant="outline"
                disabled={busy}
                className="h-11 border-[color-mix(in_srgb,var(--accent)_28%,var(--border))] bg-transparent"
                onClick={() => setChangingAccount(true)}
              >
                <Pencil className="h-4 w-4" />
                Change account
              </Button>
              <Button
                variant="outline"
                disabled={busy}
                className="h-11 border-[color-mix(in_srgb,var(--accent)_40%,var(--border))] text-[var(--accent)] shadow-[0_0_18px_rgba(0,212,224,0.12)]"
                onClick={onReconnect}
              >
                <RefreshCw className="h-4 w-4" />
                Reconnect
              </Button>
              <Button
                variant="outline"
                disabled={busy}
                className="h-11 border-[color-mix(in_srgb,var(--danger)_45%,var(--border))] text-[var(--danger)] shadow-[0_0_18px_rgba(225,29,72,0.12)]"
                onClick={() => disconnectMut.mutate()}
              >
                <Unplug className="h-4 w-4" />
                Disconnect
              </Button>
            </div>
          </div>
        ) : (
          <div className="space-y-5">
            {uxState === "SESSION_MISMATCH" ? (
              <p className="rounded-xl border border-[color-mix(in_srgb,var(--warning)_40%,transparent)] bg-[var(--warning-soft)] px-3 py-2 text-sm text-[var(--warning)]">
                Account session mismatch. Reconnect your own account.
              </p>
            ) : null}

            {serversQ.isError ? (
              <p className="text-xs text-[var(--danger)]">
                Server catalogue unavailable. Paste the exact portal server name
                below.
              </p>
            ) : null}

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5 sm:col-span-2">
                <label className="text-[11px] font-medium text-[var(--fg-subtle)]">
                  Broker
                </label>
                <BrokerSelect
                  value={brokerSlug}
                  options={
                    brokerOptions.length ? brokerOptions : MT5_BROKER_OPTIONS
                  }
                  disabled={busy}
                  onChange={onBrokerPicked}
                />
              </div>
              <div className="space-y-1.5 sm:col-span-2">
                <label className="text-[11px] font-medium text-[var(--fg-subtle)]">
                  MT5 Server
                </label>
                <ServerSelect
                  value={server}
                  options={serverRows}
                  brokerName={selectedBroker?.name}
                  loading={serversLoading}
                  disabled={busy}
                  onChange={onServerPicked}
                />
                <FieldShell>
                  <Server
                    className="h-4 w-4 shrink-0 text-[var(--fg-subtle)]"
                    aria-hidden
                  />
                  <input
                    id="bw-manual-server"
                    disabled={busy}
                    value={manualServer}
                    onChange={(e) => {
                      setManualServer(e.target.value);
                      if (e.target.value.trim()) setServer("");
                    }}
                    placeholder="Or paste exact portal server name"
                    className="h-full w-full min-w-0 bg-transparent text-sm outline-none placeholder:text-[var(--fg-subtle)]"
                  />
                </FieldShell>
              </div>
              <div className="space-y-1.5">
                <label
                  htmlFor="bw-login"
                  className="text-[11px] font-medium text-[var(--fg-subtle)]"
                >
                  MT5 Login
                </label>
                <FieldShell>
                  <UserRound
                    className="h-4 w-4 shrink-0 text-[var(--fg-subtle)]"
                    aria-hidden
                  />
                  <input
                    id="bw-login"
                    inputMode="numeric"
                    autoComplete="username"
                    disabled={busy}
                    value={login}
                    onChange={(e) => setLogin(e.target.value)}
                    placeholder="Account number"
                    className="h-full w-full min-w-0 bg-transparent text-sm outline-none placeholder:text-[var(--fg-subtle)]"
                  />
                </FieldShell>
              </div>
              <div className="space-y-1.5">
                <label
                  htmlFor="bw-password"
                  className="text-[11px] font-medium text-[var(--fg-subtle)]"
                >
                  MT5 Password
                </label>
                {showPasswordField ? (
                  <FieldShell>
                    <Lock
                      className="h-4 w-4 shrink-0 text-[var(--fg-subtle)]"
                      aria-hidden
                    />
                    <input
                      key={passwordFieldKey}
                      id="bw-password"
                      type={showPassword ? "text" : "password"}
                      autoComplete="off"
                      name="broker-password"
                      disabled={busy}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="Trading password"
                      className="h-full w-full min-w-0 bg-transparent text-sm outline-none placeholder:text-[var(--fg-subtle)]"
                    />
                    <button
                      type="button"
                      className="text-[var(--fg-subtle)] hover:text-[var(--fg)]"
                      aria-label={
                        showPassword ? "Hide password" : "Show password"
                      }
                      onClick={() => setShowPassword((v) => !v)}
                    >
                      {showPassword ? (
                        <EyeOff className="h-4 w-4" aria-hidden />
                      ) : (
                        <Eye className="h-4 w-4" aria-hidden />
                      )}
                    </button>
                  </FieldShell>
                ) : (
                  <p className="flex h-12 items-center text-sm text-[var(--fg-subtle)]">
                    Password is never displayed after submission.
                  </p>
                )}
              </div>
            </div>

            {isOperator ? (
              <div className="space-y-1.5">
                <label
                  htmlFor="bw-path"
                  className="text-[11px] font-medium text-[var(--fg-subtle)]"
                >
                  Terminal Path
                </label>
                <FieldShell>
                  <input
                    id="bw-path"
                    value={terminalPath}
                    onChange={(e) => setTerminalPath(e.target.value)}
                    placeholder="Optional — leave blank to auto-attach"
                    className="h-full w-full min-w-0 bg-transparent text-sm outline-none placeholder:text-[var(--fg-subtle)]"
                  />
                </FieldShell>
              </div>
            ) : null}

            {gatewayMt5Attached && isOperator ? (
              <p className="text-xs text-[var(--fg-subtle)]">
                {exposureQ.isError
                  ? "Gateway exposure probe unavailable — operator terminal switch still requires a successful read before leave-confirm."
                  : exposureQ.isLoading
                    ? "Reading open positions and pending orders…"
                    : exposureNeedsConfirm
                      ? `This terminal has ${exposureOpen} open position(s) and ${exposurePending} pending order(s)${exposureSymbols.length ? ` (${exposureSymbols.join(", ")})` : ""}. They stay at the broker and are not closed or moved.`
                      : "No open positions or pending orders on this terminal."}
              </p>
            ) : null}

            {gatewayMt5Attached && isOperator && exposureNeedsConfirm ? (
              <label className="flex items-start gap-2 text-sm text-[var(--fg-muted)]">
                <input
                  type="checkbox"
                  className="mt-1"
                  checked={confirmLeave}
                  onChange={(e) => setConfirmLeave(e.target.checked)}
                />
                <span>
                  I understand open positions and pending orders stay on the
                  current account. They are not closed or moved. This terminal
                  will trade only the account it verifies next.
                </span>
              </label>
            ) : null}

            {!isOperator ? (
              <div
                className="space-y-2 rounded-xl border border-[var(--border)] bg-[var(--surface-2)] px-3 py-3 text-sm text-[var(--fg-muted)]"
                data-testid="broker-auto-start"
              >
                <p>
                  Works the same on{" "}
                  <span className="font-semibold text-[var(--fg)]">demo and live</span>{" "}
                  accounts: MT5 checks the login, then the robot trades by itself
                  {accountTypeResolved === "live" ? " once you agree below" : ""}. You can
                  pause it any time in Robot control.
                </p>
                {accountTypeResolved === "live" ? (
                  <label className="flex items-start gap-2 text-[var(--fg)]">
                    <input
                      type="checkbox"
                      className="mt-1 h-4 w-4 shrink-0"
                      checked={autoStartLive}
                      disabled={busy}
                      onChange={(e) => setAutoStartLive(e.target.checked)}
                    />
                    <span>
                      Start it by itself on my{" "}
                      <span className="font-semibold">real-money</span> account too. It will
                      place real trades under my risk settings, and I can lose money.
                    </span>
                  </label>
                ) : null}
              </div>
            ) : null}

            <div className="flex flex-col gap-2 pt-1">
              <Button
                className="qf-btn-hot h-12 w-full border-0 text-[15px] font-semibold text-[var(--brand-navy)]"
                disabled={
                  connectBlocked && !(gatewayMt5Attached && !login && !password)
                }
                onClick={onConnect}
              >
                {connectMut.isPending ||
                saveMut.isPending ||
                claimMut.isPending ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Link2 className="h-4 w-4" />
                )}
                Connect MT5 Account
              </Button>
              {changingAccount && connected ? (
                <Button
                  variant="ghost"
                  disabled={busy}
                  className="h-10 w-full"
                  onClick={() => setChangingAccount(false)}
                >
                  Cancel change account
                </Button>
              ) : null}
            </div>

            {progress ? (
              <p className="flex items-center justify-center gap-2 text-sm text-[var(--accent)]">
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                {progress}
              </p>
            ) : null}
          </div>
        )}

        {showAccountCard ? (
          <p className="mt-4 text-center text-[11px] text-[var(--fg-subtle)]">
            <button
              type="button"
              className="text-[var(--fg-muted)] underline-offset-2 hover:underline"
              disabled={busy || session.refreshing}
              onClick={() => void refresh()}
            >
              <Link2Off className="mr-1 inline h-3 w-3" aria-hidden />
              Refresh status
            </button>
          </p>
        ) : null}
      </article>
    </div>
  );
}

function moneyText(value: unknown): string {
  const n = Number(value);
  if (value == null || value === "" || !Number.isFinite(n)) return "—";
  return n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

/**
 * Shown once a broker account was submitted but the user has no active plan:
 * the account is received, a subscription is needed to start trading.
 */
function BrokerSubscribeNotice({ trialOpen = false }: { trialOpen?: boolean }) {
  const meQ = useQuery({
    queryKey: ["billing-me"],
    queryFn: () => billingApi.me(),
    retry: false,
    staleTime: 15_000,
  });
  const statusQ = useQuery({
    queryKey: ["broker-connect-status"],
    queryFn: () => weltradeApi.connectStatus(),
    staleTime: 0,
  });
  if (meQ.isLoading || meQ.isError) return null;
  const allowed = asRecord(asRecord(meQ.data).robot_access).allowed === true;
  const state = str(asRecord(statusQ.data).state, "");
  if (allowed || (state !== "verifying" && state !== "connected")) return null;
  const isDemo = str(asRecord(statusQ.data).environment, "").toLowerCase() === "demo";
  if (trialOpen && isDemo) {
    return (
      <div
        role="status"
        data-testid="broker-trial-notice"
        className="mb-4 rounded-2xl border border-[color-mix(in_srgb,var(--accent)_40%,var(--border))] bg-[var(--accent-soft)] px-4 py-5 text-center sm:px-6"
      >
        <p className="text-base font-semibold text-[var(--fg)]">Your demo account is received</p>
        <p className="mx-auto mt-1.5 max-w-md text-sm leading-relaxed text-[var(--fg-muted)]">
          When MT5 accepts the login, the free trial and the robot start by themselves. Follow it
          in Robot control.
        </p>
        <DemoTrialCard className="mt-4 text-left" />
        <Button asChild variant="secondary" className="mt-3">
          <Link href="/robot-control-center">Open Robot control</Link>
        </Button>
      </div>
    );
  }
  return (
    <div
      role="status"
      data-testid="broker-subscribe-notice"
      className="mb-4 overflow-hidden rounded-2xl border border-[color-mix(in_srgb,#f25c05_40%,var(--border))] bg-[color-mix(in_srgb,#f25c05_8%,transparent)] px-4 py-5 text-center sm:px-6"
    >
      <p className="text-base font-semibold text-[var(--fg)]">
        Your broker account is received
      </p>
      <p className="mx-auto mt-1.5 max-w-md text-sm leading-relaxed text-[var(--fg-muted)]">
        A QuantForg subscription is required to continue. Subscribe to activate
        the robot on this account.
      </p>
      <Link
        href="/pricing"
        className="mt-4 inline-flex items-center gap-2.5 rounded-full bg-[linear-gradient(180deg,#ff8a1f,#f25c05)] px-8 py-3 text-base font-semibold text-white shadow-[0_12px_30px_-8px_rgba(242,92,5,0.75)] transition hover:brightness-110 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-orange-300"
      >
        <Crown className="h-4 w-4" fill="currentColor" aria-hidden />
        Subscribe Now
      </Link>
    </div>
  );
}

const VERIFY_STEPS = [
  "Account received",
  "Logging in to your broker",
  "Checking trading permission",
] as const;

/** Live verdict of the last connect: verifying → connected or rejected. */
function BrokerVerificationPanel({
  active,
  onRetry,
  onCancel,
  cancelling = false,
  planRequired = false,
}: {
  planRequired?: boolean;
  active: boolean;
  onRetry: () => void;
  onCancel?: () => void;
  cancelling?: boolean;
}) {
  const statusQ = useQuery({
    queryKey: ["broker-connect-status"],
    queryFn: () => weltradeApi.connectStatus(),
    refetchInterval: (query) => {
      const state = str(asRecord(query.state.data).state, "");
      if (state !== "verifying") return false;
      const row = asRecord(query.state.data);
      // The first minute is when the answer comes: show it at once.
      const age = Date.now() - Date.parse(str(row.submitted_at, ""));
      if (age < 60_000) return 1000;
      return row.waiting === true ? 10_000 : 2500;
    },
    staleTime: 0,
  });
  const data = asRecord(statusQ.data);
  const state = str(data.state, "");
  const broker = str(data.broker, "your broker");
  const account = str(data.account, "");
  if (!active && state !== "verifying" && state !== "rejected") return null;
  // No active plan: the subscribe notice replaces the progress card.
  if (planRequired && state !== "rejected") return null;
  if (state === "connected") {
    return (
      <div
        role="status"
        aria-live="polite"
        data-testid="broker-verification-connected"
        className="mb-4 rounded-2xl border border-[color-mix(in_srgb,var(--success)_45%,var(--border))] bg-[color-mix(in_srgb,var(--success)_12%,transparent)] px-4 py-4 text-center sm:px-5"
      >
        <p className="text-sm font-semibold text-[var(--fg)]">
          Connected to {broker} {account}
        </p>
        <p className="mt-1 text-sm text-[var(--fg-muted)]">
          {str(data.robot_state, "") === "RUNNING"
            ? "MT5 accepted the login and the robot is on. It trades this account under your own risk profile."
            : "MT5 accepted the login. Open Robot control and press Start when you want the robot to trade this account."}
        </p>
      </div>
    );
  }
  if (state === "rejected") {
    return (
      <div
        role="alert"
        data-testid="broker-verification-rejected"
        className="mb-4 rounded-2xl border border-[color-mix(in_srgb,var(--danger)_45%,var(--border))] bg-[color-mix(in_srgb,var(--danger)_10%,transparent)] px-4 py-4 text-center sm:px-5"
      >
        <p className="text-sm font-semibold text-[var(--fg)]">
          {broker} rejected this account {account}
        </p>
        <p className="mt-1 text-sm text-[var(--fg-muted)]">
          {str(data.message, "Check the login, master password and server.")}{" "}
          Nothing was kept: enter the details again to retry.
        </p>
        <Button className="mt-3" size="sm" variant="secondary" onClick={onRetry}>
          Try again
        </Button>
      </div>
    );
  }
  // In line, or our side is briefly away: the same calm message either way.
  const sinceSubmit = Date.now() - Date.parse(str(data.submitted_at, ""));
  const justSubmitted = sinceSubmit < 20_000;
  if ((data.waiting === true && !justSubmitted) || data.verifier_online === false) {
    return (
      <div
        role="status"
        aria-live="polite"
        data-testid="broker-waiting"
        className="mb-4 rounded-2xl border border-[color-mix(in_srgb,var(--accent)_35%,var(--border))] bg-[color-mix(in_srgb,var(--accent-soft)_55%,transparent)] px-4 py-4 text-center sm:px-5"
      >
        <p className="flex items-center justify-center gap-2 text-sm font-semibold text-[var(--fg)]">
          <span
            aria-hidden
            className="inline-block h-2 w-2 animate-pulse rounded-full bg-[var(--accent)]"
          />
          Waiting to connect {broker} {account}
        </p>
        <p className="mt-2 text-sm text-[var(--fg-muted)]">
          Your account is saved. It connects by itself, and we email you as soon as it is
          connected. You don&apos;t need to submit it again.
        </p>
        {onCancel ? (
          <Button
            className="mt-3"
            size="sm"
            variant="outline"
            disabled={cancelling}
            onClick={onCancel}
          >
            <Unplug className="h-4 w-4" />
            {cancelling ? "Disconnecting…" : "Cancel and disconnect"}
          </Button>
        ) : null}
      </div>
    );
  }
  return (
    <div
      role="status"
      aria-live="polite"
      data-testid="broker-queued-for-terminal"
      className="mb-4 rounded-2xl border border-[color-mix(in_srgb,var(--accent)_35%,var(--border))] bg-[color-mix(in_srgb,var(--accent-soft)_55%,transparent)] px-4 py-4 sm:px-5"
    >
      <p className="text-center text-sm font-semibold text-[var(--fg)]">
        Verifying with {broker} {account}
      </p>
      <ol className="mx-auto mt-3 max-w-xs space-y-1.5 text-sm text-[var(--fg-muted)]">
        {VERIFY_STEPS.map((step, index) => (
          <li key={step} className="flex items-center gap-2">
            <span
              aria-hidden
              className={cn(
                "inline-block h-2 w-2 rounded-full",
                index === 0
                  ? "bg-[var(--success)]"
                  : "animate-pulse bg-[var(--accent)]",
              )}
            />
            {step}
          </li>
        ))}
      </ol>
        <p className="mt-3 text-center text-xs text-[var(--fg-subtle)]">
          {str(data.message, "") ||
            "Your broker is checking the login. This usually takes a few seconds."}{" "}
          This page updates by itself, and we also email you the result.
        </p>
      {onCancel ? (
        <div className="mt-3 text-center">
          <Button
            size="sm"
            variant="outline"
            disabled={cancelling}
            data-testid="broker-cancel-verification"
            onClick={onCancel}
          >
            <Unplug className="h-4 w-4" />
            {cancelling ? "Disconnecting…" : "Cancel and disconnect"}
          </Button>
        </div>
      ) : null}
    </div>
  );
}
