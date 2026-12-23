"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BellRing, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { apiFetch } from "@/lib/api/client";

type Alert = {
  id: string;
  direction: "above" | "below";
  level: number;
  note: string | null;
  created_at: string;
  triggered_at: string | null;
  triggered_price: number | null;
};

const PATH = "/intelligence/price-alerts";

/** "Tell me when gold reaches …" — in-app and Telegram (when linked). */
export function PriceAlertsCard() {
  const qc = useQueryClient();
  const [level, setLevel] = useState("");
  const [direction, setDirection] = useState<"above" | "below">("above");
  const q = useQuery({
    queryKey: ["price-alerts"],
    queryFn: () => apiFetch<{ alerts: Alert[] }>(PATH),
    refetchInterval: 30_000,
    retry: 1,
  });
  const refresh = () => qc.invalidateQueries({ queryKey: ["price-alerts"] });
  const create = useMutation({
    mutationFn: () =>
      apiFetch(PATH, { method: "POST", body: { direction, level: Number(level) } }),
    onSuccess: () => {
      setLevel("");
      void refresh();
    },
  });
  const remove = useMutation({
    mutationFn: (id: string) => apiFetch(`${PATH}/${id}`, { method: "DELETE" }),
    onSuccess: refresh,
  });
  if (q.isError) return null;
  const alerts = q.data?.alerts ?? [];
  const valid = Number(level) >= 100;
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <BellRing className="h-4 w-4 text-[var(--accent)]" aria-hidden />
          Gold price alerts
        </CardTitle>
        <p className="text-xs text-[var(--fg-muted)]">
          Get told when XAUUSD reaches a level: here and on Telegram if you linked it.
        </p>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <form
          className="flex flex-wrap gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (valid) create.mutate();
          }}
        >
          <select
            aria-label="Direction"
            value={direction}
            onChange={(e) => setDirection(e.target.value as "above" | "below")}
            className="h-10 rounded-lg border border-[var(--border)] bg-[var(--surface)] px-2 text-sm"
          >
            <option value="above">Rises to</option>
            <option value="below">Falls to</option>
          </select>
          <Input
            aria-label="Price level"
            inputMode="decimal"
            placeholder="e.g. 4300"
            value={level}
            onChange={(e) => setLevel(e.target.value.replace(/[^0-9.]/g, ""))}
            className="w-32"
          />
          <Button type="submit" size="sm" disabled={!valid || create.isPending}>
            Add alert
          </Button>
        </form>
        {create.isError ? (
          <p className="text-xs text-[var(--danger)]">
            {create.error instanceof Error ? create.error.message : "Could not add the alert."}
          </p>
        ) : null}
        {alerts.length === 0 && q.isSuccess ? (
          <p className="text-xs text-[var(--fg-muted)]">No alerts yet.</p>
        ) : null}
        <ul className="space-y-1">
          {alerts.map((a) => (
            <li
              key={a.id}
              className="flex items-center justify-between rounded-md border border-[var(--border)] px-3 py-2"
            >
              <span className={a.triggered_at ? "text-[var(--fg-muted)]" : ""}>
                {a.direction === "above" ? "Rises to" : "Falls to"}{" "}
                <b>{a.level.toLocaleString("en-US", { minimumFractionDigits: 2 })}</b>
                {a.triggered_at
                  ? ` · reached ${new Date(a.triggered_at).toLocaleString()}`
                  : " · waiting"}
              </span>
              <button
                type="button"
                aria-label="Delete alert"
                onClick={() => remove.mutate(a.id)}
                className="text-[var(--fg-subtle)] hover:text-[var(--danger)]"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </li>
          ))}
        </ul>
      </CardContent>
    </Card>
  );
}
