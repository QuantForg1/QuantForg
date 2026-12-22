"use client";

import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { apiFetch } from "@/lib/api/client";

type Setting = {
  key: string;
  label: string;
  help?: string;
  value: string | null;
  env_value: string | null;
  effective: string | null;
  source: "admin" | "env";
  updated_by?: string | null;
  updated_at?: string | null;
};

type Payload = { settings: Setting[] };

const PATH = "/ite/reliability/trend-strategy/settings";

/** Admin-editable robot settings. Saved in the database, survive restarts,
 * picked up by the robot within 30 seconds. Live execution is NOT here. */
export function TrendSettingsPanel() {
  const qc = useQueryClient();
  const q = useQuery({ queryKey: ["ite", "trend-settings"], queryFn: () => apiFetch<Payload>(PATH) });
  const [draft, setDraft] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!q.data) return;
    const next: Record<string, string> = {};
    for (const s of q.data.settings) next[s.key] = s.effective ?? "";
    setDraft(next);
  }, [q.data]);

  const save = useMutation({
    mutationFn: (values: Record<string, string | null>) =>
      apiFetch<Payload>(PATH, { method: "PUT", body: { values } }),
    onSuccess: (data) => {
      setError(null);
      qc.setQueryData(["ite", "trend-settings"], data);
    },
    onError: (e: unknown) => setError(e instanceof Error ? e.message : "Save failed"),
  });

  const settings = q.data?.settings ?? [];
  const changed = settings.filter((s) => (draft[s.key] ?? "") !== (s.effective ?? ""));

  return (
    <Card>
      <CardHeader>
        <CardTitle>Robot settings (Admin)</CardTitle>
        <p className="text-xs text-[var(--fg-muted)]">
          Saved in the database and used by the robot within 30 s. Clear a field and save to go back to
          the Railway value. Turning live execution on or off is not done here.
        </p>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        {q.isLoading ? <p>Loading…</p> : null}
        {q.isError ? <p className="text-[var(--danger)]">Could not load settings.</p> : null}
        {settings.map((s) => (
          <div key={s.key} className="grid gap-1 sm:grid-cols-[1fr_12rem_auto] sm:items-center">
            <label htmlFor={s.key} className="text-[var(--fg)]">
              {s.label}
              {s.help ? <span className="block text-xs text-[var(--fg-muted)]">{s.help}</span> : null}
              <span className="block text-[10px] text-[var(--fg-muted)]">{s.key}</span>
            </label>
            <Input
              id={s.key}
              value={draft[s.key] ?? ""}
              onChange={(e) => setDraft((d) => ({ ...d, [s.key]: e.target.value }))}
            />
            <Badge tone={s.source === "admin" ? "accent" : "neutral"}>{s.source}</Badge>
          </div>
        ))}
        {error ? <p className="text-[var(--danger)]">{error}</p> : null}
        <Button
          disabled={!changed.length || save.isPending}
          onClick={() =>
            save.mutate(
              Object.fromEntries(changed.map((s) => [s.key, (draft[s.key] ?? "").trim() || null])),
            )
          }
        >
          {save.isPending ? "Saving…" : `Save ${changed.length || ""} change${changed.length === 1 ? "" : "s"}`}
        </Button>
      </CardContent>
    </Card>
  );
}
