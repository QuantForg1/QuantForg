"use client";

import { useQuery } from "@tanstack/react-query";
import { Sparkles } from "lucide-react";
import Link from "next/link";
import { AssistantMarkdown } from "@/components/trading/assistant-message";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api/client";

type Brief = { date: string; created_at: string; content: string; price_at: number | null };

/** Today's QuantForg AI gold outlook (written once a day, before the London open). */
export function MorningBriefCard() {
  const q = useQuery({
    queryKey: ["morning-brief"],
    queryFn: () => apiFetch<{ brief: Brief | null }>("/intelligence/morning-brief"),
    staleTime: 10 * 60_000,
    retry: 1,
  });
  const b = q.data?.brief;
  if (q.isError || (q.isSuccess && !b)) return null;
  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between gap-2">
        <CardTitle className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-[var(--accent)]" aria-hidden />
          Today&apos;s gold brief
        </CardTitle>
        {b ? (
          <span className="text-xs text-[var(--fg-muted)]">
            {new Date(`${b.date}T00:00:00Z`).toLocaleDateString(undefined, {
              weekday: "short",
              day: "numeric",
              month: "short",
            })}
            {b.price_at ? ` · gold ${b.price_at.toLocaleString("en-US")}` : ""}
          </span>
        ) : null}
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        {q.isLoading ? <p className="text-[var(--fg-muted)]">Loading…</p> : null}
        {b ? <AssistantMarkdown text={b.content} compact /> : null}
        <Link href="/ai-assistant" className="text-xs text-[var(--accent)] underline-offset-2 hover:underline">
          Ask QuantForg AI about today&apos;s brief →
        </Link>
      </CardContent>
    </Card>
  );
}
