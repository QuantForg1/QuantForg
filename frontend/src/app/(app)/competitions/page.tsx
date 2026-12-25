"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Trophy } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";
import { LinkAccountDialog } from "@/components/connect/link-account-dialog";
import { PageMotion } from "@/components/desk/motion";
import { CompetitionRules, CompetitionSummary, Leaderboard } from "@/components/growth/leaderboard";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { growthApi, pct } from "@/lib/growth/api";

const field =
  "h-10 w-full rounded-[var(--radius-sm)] border border-[var(--border)] bg-[var(--bg-elevated)] px-3 text-sm text-[var(--fg)]";

function JoinCard() {
  const qc = useQueryClient();
  const me = useQuery({ queryKey: ["growth", "competition", "me"], queryFn: growthApi.competitionMe, refetchInterval: 60_000 });
  const board = useQuery({ queryKey: ["growth", "competition", "board"], queryFn: growthApi.competition });
  const [linkOpen, setLinkOpen] = useState(false);
  const [account, setAccount] = useState("");
  const [name, setName] = useState("");
  const join = useMutation({
    mutationFn: () => growthApi.joinCompetition(account || me.data?.eligible_accounts[0]?.id || "", name.trim()),
    onSuccess: () => {
      toast.success("You are in. Good luck this month.");
      void qc.invalidateQueries({ queryKey: ["growth", "competition"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const leave = useMutation({
    mutationFn: growthApi.leaveCompetition,
    onSuccess: () => {
      toast.success("You left this month's competition.");
      void qc.invalidateQueries({ queryKey: ["growth", "competition"] });
    },
    onError: (e: Error) => toast.error(e.message),
  });

  if (!me.data || !board.data) return null;
  const d = me.data;
  const c = board.data;

  if (d.joined) {
    const r = d.result;
    return (
      <Card>
        <CardContent className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="min-w-0">
            <p className="text-xs font-medium text-[var(--fg-muted)]">You are competing as</p>
            <p className="mt-0.5 truncate text-lg font-semibold text-[var(--fg)]">{d.display_name}</p>
            {r ? (
              <p className="mt-1 text-sm text-[var(--fg-muted)]">
                {r.rank ? `Rank ${r.rank} · ` : ""}
                <span style={{ color: r.return_pct >= 0 ? "var(--success)" : "var(--danger)" }}>{pct(r.return_pct)}</span>
                {` · ${r.trades} trade${r.trades === 1 ? "" : "s"} · max drawdown ${r.max_drawdown_pct.toFixed(1)}%`}
              </p>
            ) : null}
            {r?.status === "needs_trades" ? (
              <p className="mt-1 text-xs text-[var(--warning)]">
                Make {c.rules.min_trades - r.trades} more closed trade{c.rules.min_trades - r.trades === 1 ? "" : "s"} to be ranked.
              </p>
            ) : null}
          </div>
          {c.live ? (
            <Button variant="secondary" onClick={() => leave.mutate()} disabled={leave.isPending}>
              Leave this month
            </Button>
          ) : null}
        </CardContent>
      </Card>
    );
  }

  if (!c.open_for_entries) {
    return (
      <Card>
        <CardContent className="p-5 text-sm leading-6 text-[var(--fg-muted)]">
          Entries for this month are closed. The next competition opens on the first day of next month.
        </CardContent>
      </Card>
    );
  }

  if (d.eligible_accounts.length === 0) {
    return (
      <Card>
        <CardContent className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
          <div className="min-w-0">
            <p className="text-base font-semibold text-[var(--fg)]">Link a demo account to join</p>
            <p className="mt-1 text-sm leading-6 text-[var(--fg-muted)]">
              Open a free demo account with any MT5 broker, then add the read-only QuantForg Connect app to it. It
              only reads your account. It never places trades.
            </p>
          </div>
          <Button onClick={() => setLinkOpen(true)}>Link a demo account</Button>
          <LinkAccountDialog open={linkOpen} onOpenChange={setLinkOpen} onLinked={() => void me.refetch()} />
        </CardContent>
      </Card>
    );
  }

  const valid = name.trim().length >= 3 && name.trim().length <= 24;
  return (
    <Card>
      <CardContent className="p-5">
        <p className="text-base font-semibold text-[var(--fg)]">Join this month</p>
        <p className="mt-1 text-sm text-[var(--fg-muted)]">
          Your display name is public. Do not use your real full name or email.
        </p>
        <form
          className="mt-4 grid gap-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto] sm:items-end"
          onSubmit={(e) => {
            e.preventDefault();
            if (valid) join.mutate();
          }}
        >
          <label className="block min-w-0">
            <span className="mb-1.5 block text-xs font-medium text-[var(--fg-muted)]">Demo account</span>
            <select className={field} value={account || d.eligible_accounts[0]?.id} onChange={(e) => setAccount(e.target.value)}>
              {d.eligible_accounts.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.label}
                  {a.login ? ` · ${a.login}` : ""}
                  {a.online ? "" : " · offline"}
                </option>
              ))}
            </select>
          </label>
          <label className="block min-w-0">
            <span className="mb-1.5 block text-xs font-medium text-[var(--fg-muted)]">Display name</span>
            <input
              className={field}
              value={name}
              onChange={(e) => setName(e.target.value)}
              maxLength={24}
              placeholder="e.g. KigaliGold"
              autoComplete="off"
            />
          </label>
          <Button type="submit" disabled={!valid || join.isPending}>
            {join.isPending ? "Joining…" : "Join"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}

export default function CompetitionsPage() {
  const board = useQuery({ queryKey: ["growth", "competition", "board"], queryFn: growthApi.competition, refetchInterval: 60_000 });
  const me = useQuery({ queryKey: ["growth", "competition", "me"], queryFn: growthApi.competitionMe });
  const c = board.data;
  return (
    <PageMotion>
      <PageHeader
        eyebrow="Community"
        title="Monthly demo competition"
        description="Trade a demo account for a month and climb the leaderboard. Free, no money at risk. The top traders win free months of QuantForg."
        actions={
          <Button asChild variant="secondary">
            <Link href="/competition">Public page</Link>
          </Button>
        }
      />
      {board.isError ? (
        <Card>
          <CardContent className="p-6 text-sm text-[var(--fg-muted)]">
            The leaderboard could not load. <button className="underline" onClick={() => void board.refetch()}>Try again</button>
          </CardContent>
        </Card>
      ) : null}
      {c ? (
        <div className="space-y-5">
          <CompetitionSummary c={c} />
          <JoinCard />
          <Leaderboard c={c} highlight={me.data?.display_name} />
          <Card>
            <CardContent className="p-5">
              <p className="mb-3 flex items-center gap-2 text-base font-semibold text-[var(--fg)]">
                <Trophy className="size-4 text-[var(--accent)]" aria-hidden /> Rules
              </p>
              <CompetitionRules c={c} />
            </CardContent>
          </Card>
        </div>
      ) : board.isLoading ? (
        <div className="h-64 animate-pulse rounded-[var(--radius-os)] bg-[var(--surface-2)]" />
      ) : null}
    </PageMotion>
  );
}
