"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { Building2, RefreshCw } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { PageHeader } from "@/components/layout/page-header";
import { AdminBrokerAccounts } from "@/components/admin/admin-broker-accounts";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  DeskEmpty,
  DeskError,
  DeskSkeleton,
  DeskTable,
} from "@/components/desk/primitives";
import { NocPanel } from "@/components/ops/noc/noc-primitives";
import { brokerConnectivityApi, customerOpsApi } from "@/lib/api/endpoints";
import { asList, asRecord, num, str } from "@/lib/desk";
import { useAuth } from "@/providers/auth-provider";
import {
  canAccessIteOps,
  iteOpsAccessDeniedMessage,
} from "@/lib/auth/ite-ops-access";
import { workerSlotStatus } from "@/lib/broker/worker-slot-status";
import {
  brokerTradingReadinessDisplayLabel,
  brokerVerificationDisplayLabel,
  isBrokerVerifiedStatus,
} from "@/lib/broker/mt5-broker-catalog";

function fmt(v: unknown, fallback = "—"): string {
  if (v === null || v === undefined || v === "") return fallback;
  return String(v);
}

function registryStatusLabel(row: Record<string, unknown>): string {
  const explicit = str(row.display_label, "");
  if (explicit && explicit !== "FUNDING_REQUIRED" && explicit !== "OWNER_VERIFIED_LIVE") {
    return explicit;
  }
  const code = str(row.verification_status, "");
  if (code === "VERIFIED_LIVE" || code === "VERIFIED_DEMO") return "Verified";
  if (code === "OWNER_VERIFIED_LIVE" || code === "FUNDING_REQUIRED") return "Verified";
  return brokerVerificationDisplayLabel(str(row.connection_status, "not_verified"));
}

function registryReadinessLabel(row: Record<string, unknown>): string {
  return brokerTradingReadinessDisplayLabel({
    trading_readiness_display: str(row.trading_readiness_display, ""),
    display_label: str(row.display_label, ""),
    verification_status: str(row.verification_status, ""),
    connection_status: str(row.connection_status, ""),
    trading_readiness: str(row.trading_readiness, ""),
  });
}

function healthTone(
  health: string,
): "success" | "warning" | "danger" | "neutral" {
  const h = health.toLowerCase();
  if (h === "healthy" || h === "connected" || h === "ok") return "success";
  if (h === "unknown" || h === "") return "neutral";
  if (h.includes("degrad") || h.includes("latency")) return "warning";
  return "danger";
}

export default function AdminBrokersPage() {
  const { user, opsReady, isAuthenticated } = useAuth();
  const allowed = canAccessIteOps(user);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const brokersQ = useQuery({
    queryKey: ["admin-brokers-center"],
    queryFn: () => customerOpsApi.brokers(),
    enabled: allowed && opsReady && isAuthenticated,
    retry: 1,
    staleTime: 20_000,
  });

  const fleetQ = useQuery({
    queryKey: ["admin-brokers-fleet"],
    queryFn: () => customerOpsApi.fleet(),
    enabled: allowed && opsReady && isAuthenticated,
    retry: false,
    staleTime: 60_000,
  });
  const registryQ = useQuery({
    queryKey: ["admin-mt5-broker-registry"],
    queryFn: brokerConnectivityApi.mt5BrokerRegistry,
    enabled: allowed && opsReady && isAuthenticated,
    retry: false,
    staleTime: 60_000,
  });
  const workerOpsQ = useQuery({
    queryKey: ["admin-mt5-worker-ops"],
    queryFn: brokerConnectivityApi.mt5WorkerOps,
    enabled: allowed && opsReady && isAuthenticated,
    retry: false,
    staleTime: 5_000,
    refetchInterval: 10_000,
  });

  const emailByUserId = useMemo(() => {
    const map = new Map<string, string>();
    const fleet = asRecord(fleetQ.data);
    for (const row of asList(fleet.customers)) {
      const r = asRecord(row);
      const id = str(r.id ?? r.customer_id ?? r.user_id, "");
      const email = str(r.email, "");
      if (id && email) map.set(id, email);
    }
    return map;
  }, [fleetQ.data]);

  if (!allowed) {
    return (
      <DeskError
        message={iteOpsAccessDeniedMessage(user, undefined, "Broker Management")}
      />
    );
  }

  if (!opsReady || brokersQ.isLoading || brokersQ.isPending) {
    return <DeskSkeleton variant="page" />;
  }

  if (brokersQ.isError && !brokersQ.data) {
    return (
      <DeskError
        message={iteOpsAccessDeniedMessage(
          user,
          brokersQ.error,
          "Broker Management",
        )}
        onRetry={() => void brokersQ.refetch()}
      />
    );
  }

  const data = asRecord(brokersQ.data);
  const connections = asList(data.connections);
  const history = asList(data.connection_history);
  const connected = num(data.connected, NaN);
  const total = num(data.count, connections.length);
  const registry = asRecord(registryQ.data);
  const registryBrokers = asList(registry.brokers);
  const registryServers = asRecord(registry.servers);
  const gatewayMeta = asRecord(registry.gateway);
  const workerOps = asRecord(workerOpsQ.data);
  const workerRows = asList(workerOps.workers).filter(
    (row) => asRecord(row).revoked !== true,
  );
  const busySlots = workerRows.filter(
    (row) => workerSlotStatus(asRecord(row)).assigned,
  ).length;
  const matrix = asRecord(workerOps.verification_matrix);
  const matrixRows = asList(matrix.brokers);

  const selected =
    connections.find((row) => {
      const r = asRecord(row);
      return str(r.id, "") === selectedId;
    }) ?? null;
  const selectedRec = selected ? asRecord(selected) : null;

  return (
    <div className="min-w-0 space-y-4">
      <PageHeader
        eyebrow="Broker Management"
        title="Connected brokers"
        description="Manage every customer broker account (disconnect, enable, remove) and review connection health. Credentials and tokens are never returned; every change is audited."
        actions={
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              variant="outline"
              disabled={brokersQ.isFetching}
              onClick={() => void brokersQ.refetch()}
            >
              <RefreshCw className="mr-1.5 h-3.5 w-3.5" aria-hidden />
              Refresh
            </Button>
            <Button asChild size="sm" variant="secondary">
              <Link href="/admin/customer-ops#brokers">COP brokers</Link>
            </Button>
          </div>
        }
      />
      <AdminBrokerAccounts />

      <div className="flex flex-wrap items-center gap-2">
        <Badge tone="neutral">As of {fmt(data.as_of)}</Badge>
        <Badge tone="success">
          credentials exposed · {fmt(data.credentials_exposed, "false")}
        </Badge>
        <Badge tone="neutral">
          QuantForg gateway · {Number.isFinite(connected) ? `${connected} connected` : "—"} of{" "}
          {total}
        </Badge>
        {data.fabricated === true ? (
          <Badge tone="warning">Synthetic payload</Badge>
        ) : null}
      </div>

      <NocPanel title="Windows MT5 workers & verification">
        <p className="mb-3 text-[12px] text-[var(--fg-muted)]">
          {fmt(
            workerOps.note,
            "Outbound Windows workers report health to Railway. Passwords are never shown.",
          )}
        </p>
        {workerOpsQ.isError ? (
          <p className="text-[12px] text-[var(--danger)]">
            Worker ops unavailable. Registry below still loads independently.
          </p>
        ) : workerRows.length === 0 ? (
          <p className="text-[12px] text-[var(--fg-muted)]">
            No terminal has reported yet. Terminals on the VPS appear here by themselves.
          </p>
        ) : (
          <>
            <p className="mb-3 text-[12px] text-[var(--fg)]">
              {busySlots} of {workerRows.length} terminals in use. Customers wait in line
              when all are busy.
            </p>
            <ul className="grid gap-2 sm:grid-cols-2">
              {workerRows.map((row) => {
                const r = asRecord(row);
                const s = workerSlotStatus(r);
                return (
                  <li
                    key={fmt(r.worker_id)}
                    className="min-w-0 rounded-[var(--radius-os)] border border-[var(--border)] px-3 py-2.5 text-[13px]"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium text-[var(--fg)]">
                        Terminal {fmt(r.slot_id)}
                      </span>
                      <Badge tone={s.tone}>{s.label}</Badge>
                    </div>
                    <p className="mt-1 break-words text-[var(--fg-muted)]">
                      {s.assigned
                        ? `${fmt(r.customer_broker)} · ${fmt(r.customer_server)} · ${fmt(r.customer_login)} · ${fmt(r.customer_environment)}`
                        : "No customer. Ready for the next account."}
                    </p>
                    {s.detail ? (
                      <p className="mt-1 text-[12px] text-[var(--warning)]">{s.detail}</p>
                    ) : null}
                    <p className="mt-1 text-[11px] text-[var(--fg-subtle)]">
                      Last signal {fmt(r.last_heartbeat_at).slice(0, 19).replace("T", " ")} UTC
                    </p>
                  </li>
                );
              })}
            </ul>
          </>
        )}
      </NocPanel>

      <NocPanel title="Demo / Live login proof per broker">
        <p className="mb-3 text-[12px] text-[var(--fg-muted)]">
          Passwords are never shown.
          Proven = MT5 accepted a real login. Open = customers can connect; it turns to
          Proven with the first login.
        </p>
        {matrixRows.length === 0 ? (
          <p className="text-[12px] text-[var(--fg-muted)]">
            Matrix unavailable until worker-ops / registry loads.
          </p>
        ) : (
          <DeskTable
            columns={["Broker", "Connectable", "Demo", "Live", "Verified servers"]}
            rows={matrixRows.map((row) => {
              const r = asRecord(row);
              const servers = asList(r.verified_servers)
                .map((s) => str(asRecord(s).name, ""))
                .filter(Boolean)
                .join(", ");
              const proof = (env: "demo" | "live") => {
                const pass = str(asRecord(r[env]).status) === "PASS";
                return (
                  <Badge key={`${str(r.broker)}-${env}`} tone={pass ? "success" : "neutral"}>
                    {pass ? "Proven" : "Open"}
                  </Badge>
                );
              };
              return [
                fmt(r.name, str(r.broker, "—")),
                r.connectable === true ? "Yes" : "No",
                proof("demo"),
                proof("live"),
                servers || "—",
              ];
            })}
          />
        )}
      </NocPanel>

      <NocPanel title="MT5 broker registry & verified servers">
        <p className="mb-3 text-[12px] text-[var(--fg-muted)]">
          {fmt(
            gatewayMeta.note,
            "Windows MT5 terminal required. Passwords are never shown here.",
          )}
        </p>
        {registryQ.isError ? (
          <p className="text-[12px] text-[var(--danger)]">
            Registry unavailable. Connected inventory below still uses the existing COP path.
          </p>
        ) : (
          <DeskTable
            columns={[
              "Broker",
              "Status",
              "Readiness",
              "Connectable",
              "Trade allowed",
              "Verified servers",
              "Last verified",
            ]}
            rows={registryBrokers.map((row) => {
              const r = asRecord(row);
              const slug = str(r.slug, "");
              const serverRows = asList(registryServers[slug]);
              const latest = serverRows
                .map((s) => str(asRecord(s).verified_at, ""))
                .filter(Boolean)
                .sort()
                .at(-1);
              const names = serverRows
                .map((s) => str(asRecord(s).name, ""))
                .filter(Boolean)
                .join(", ");
              const statusLabel = registryStatusLabel(r);
              const readinessLabel = registryReadinessLabel(r);
              const verified = isBrokerVerifiedStatus(
                str(r.connection_status, ""),
              ) || statusLabel === "Verified";
              const tradeAllowed = r.trade_allowed === true;
              return [
                fmt(r.name, slug || "—"),
                <Badge
                  key={`${slug}-status`}
                  tone={verified ? "success" : "neutral"}
                >
                  {statusLabel}
                </Badge>,
                <Badge
                  key={`${slug}-ready`}
                  tone={
                    readinessLabel === "Verified" || readinessLabel === "Ready"
                      ? "success"
                      : "neutral"
                  }
                >
                  {readinessLabel}
                </Badge>,
                r.connectable === true ? "Yes" : "No",
                tradeAllowed ? "Yes" : "No",
                names || "—",
                latest ? latest.slice(0, 19) : "—",
              ];
            })}
          />
        )}
      </NocPanel>

      {connections.length === 0 ? (
        <DeskEmpty
          icon={Building2}
          title="No broker connections"
          description="Production MT5 connection rows will appear here when customers link accounts."
        />
      ) : (
        <div className="grid gap-4 xl:grid-cols-[minmax(0,1.4fr)_minmax(20rem,0.8fr)]">
          <NocPanel title="Broker inventory">
            <DeskTable
              columns={[
                "Broker",
                "Owner",
                "Account",
                "Server",
                "Health",
                "Latency",
                "Last sync",
              ]}
              rows={connections.map((row) => {
                const r = asRecord(row);
                const id = str(r.id, "");
                const uid = str(r.user_id, "");
                const owner = emailByUserId.get(uid) || uid || "—";
                const health = str(r.connection_health, "unknown");
                return [
                  <button
                    key={`${id}-broker`}
                    type="button"
                    className="text-left font-medium text-[var(--fg)] hover:text-[var(--accent)]"
                    onClick={() => setSelectedId(id || null)}
                  >
                    {fmt(r.broker, "MT5")}
                  </button>,
                  uid ? (
                    <Link
                      key={`${id}-owner`}
                      href={`/admin/users/${encodeURIComponent(uid)}`}
                      className="text-[var(--accent)] hover:underline"
                    >
                      {owner}
                    </Link>
                  ) : (
                    owner
                  ),
                  <span key={`${id}-login`} className="font-mono text-[12px]">
                    {fmt(r.login)}
                  </span>,
                  fmt(r.server),
                  <Badge key={`${id}-health`} tone={healthTone(health)}>
                    {health}
                  </Badge>,
                  fmt(r.latency_ms),
                  fmt(r.last_heartbeat).slice(0, 19),
                ];
              })}
            />
          </NocPanel>

          <div className="space-y-4">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">Connection detail</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-[12px] text-[var(--fg-muted)]">
                {!selectedRec ? (
                  <p>Select a broker row to inspect ownership and health.</p>
                ) : (
                  <>
                    <p>
                      <span className="text-[var(--fg-subtle)]">Broker · </span>
                      {fmt(selectedRec.broker, "MT5")}
                    </p>
                    <p>
                      <span className="text-[var(--fg-subtle)]">Server · </span>
                      {fmt(selectedRec.server)}
                    </p>
                    <p>
                      <span className="text-[var(--fg-subtle)]">Account · </span>
                      <span className="font-mono">{fmt(selectedRec.login)}</span>
                    </p>
                    <p>
                      <span className="text-[var(--fg-subtle)]">Owner · </span>
                      {selectedRec.user_id ? (
                        <Link
                          href={`/admin/users/${encodeURIComponent(String(selectedRec.user_id))}`}
                          className="text-[var(--accent)] hover:underline"
                        >
                          {emailByUserId.get(String(selectedRec.user_id)) ||
                            String(selectedRec.user_id)}
                        </Link>
                      ) : (
                        "—"
                      )}
                    </p>
                    <p>
                      <span className="text-[var(--fg-subtle)]">Health · </span>
                      {fmt(selectedRec.connection_health)}
                    </p>
                    <p>
                      <span className="text-[var(--fg-subtle)]">
                        Last sync ·{" "}
                      </span>
                      {fmt(selectedRec.last_heartbeat)}
                    </p>
                    <p>
                      <span className="text-[var(--fg-subtle)]">
                        Trading permission ·{" "}
                      </span>
                      {fmt(selectedRec.trading_permission)}
                    </p>
                    <p>
                      <span className="text-[var(--fg-subtle)]">
                        Auto-trading ·{" "}
                      </span>
                      {fmt(selectedRec.auto_trading_status)}
                    </p>
                    <p>
                      <span className="text-[var(--fg-subtle)]">
                        Last error ·{" "}
                      </span>
                      {fmt(selectedRec.last_error)}
                    </p>
                    <p className="pt-2 text-[11px] text-[var(--fg-subtle)]">
                      Revoke/disconnect and ownership transfer are not exposed
                      on this admin surface. Use the customer&apos;s own broker
                      settings or authorized support workflows.
                    </p>
                  </>
                )}
              </CardContent>
            </Card>

            <NocPanel title="Connection history">
              {history.length === 0 ? (
                <p className="text-[12px] text-[var(--fg-muted)]">
                  No COP broker history events recorded yet.
                </p>
              ) : (
                <ul className="max-h-64 space-y-1 overflow-y-auto text-[12px]">
                  {history.slice(0, 40).map((row, i) => {
                    const r = asRecord(row);
                    return (
                      <li
                        key={str(r.id ?? r.at, `hist-${i}`)}
                        className="flex justify-between gap-2 border-b border-[var(--border)] py-1.5 last:border-0"
                      >
                        <span className="truncate">
                          {fmt(r.action ?? r.event ?? r.note ?? r.type)}
                        </span>
                        <span className="shrink-0 text-[var(--fg-muted)]">
                          {fmt(r.at ?? r.created_at).slice(0, 19)}
                        </span>
                      </li>
                    );
                  })}
                </ul>
              )}
            </NocPanel>
          </div>
        </div>
      )}
    </div>
  );
}
