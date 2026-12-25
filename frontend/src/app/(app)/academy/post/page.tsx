"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CandlestickChart, Eye, Globe, Lock, Send, ShieldCheck, Sparkles, X } from "lucide-react";
import { TradeCard, type SharedTrade } from "@/components/community/trade-card";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { PageMotion } from "@/components/desk/motion";
import { MyAvatar } from "@/components/profile/user-avatar";
import { apiFetch } from "@/lib/api/client";
import { POST_TOPICS, topicLabel, withTopic } from "@/lib/community/post-topics";
import { cn } from "@/lib/utils";

const MAX = 2000;
const DRAFT_KEY = "qf-post-draft-v1";

const REJECTIONS: Record<string, string> = {
  rate_limited: "You're posting too fast. Please wait a minute.",
  invalid_post: "Posts must be 1 to 2,000 characters.",
  unavailable: "The feed is unavailable right now. Your draft is saved.",
};

const RULES = [
  "Share your own analysis and experience.",
  "No selling signals, courses or accounts, and no links to groups.",
  "No promises of profit. Losses happen, and that's fine to talk about.",
  "Never post passwords, account numbers or personal details.",
];

function readDraft(): { topic: string | null; body: string; visibility: string } | null {
  try {
    const raw = window.localStorage.getItem(DRAFT_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export default function CreatePostPage() {
  const router = useRouter();
  const qc = useQueryClient();
  const [topic, setTopic] = useState<string | null>("idea");
  const [body, setBody] = useState("");
  const [visibility, setVisibility] = useState("public");
  const [busy, setBusy] = useState(false);
  const [preview, setPreview] = useState(false);
  const [restored, setRestored] = useState(false);
  const [picking, setPicking] = useState(false);
  const [trade, setTrade] = useState<SharedTrade | null>(null);
  const myTrades = useQuery({
    queryKey: ["community", "my-trades"],
    queryFn: () => apiFetch<{ trades: SharedTrade[] }>("/community/my-trades"),
    enabled: picking,
    staleTime: 60_000,
  });
  const ref = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const d = readDraft();
    if (d?.body) {
      setTopic(d.topic);
      setBody(d.body);
      setVisibility(d.visibility || "public");
      setRestored(true);
    }
    ref.current?.focus();
  }, []);

  useEffect(() => {
    try {
      if (body.trim()) window.localStorage.setItem(DRAFT_KEY, JSON.stringify({ topic, body, visibility }));
      else window.localStorage.removeItem(DRAFT_KEY);
    } catch {
      /* storage can be unavailable */
    }
  }, [topic, body, visibility]);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.max(220, el.scrollHeight)}px`;
  }, [body, preview]);

  const full = withTopic(topic, body);
  const left = MAX - full.length;
  const valid = body.trim().length >= 2 && left >= 0;
  const active = POST_TOPICS.find((t) => t.id === topic);

  async function submit() {
    if (!valid || busy) return;
    setBusy(true);
    try {
      const r = await apiFetch<Record<string, unknown>>("/community/posts", {
        method: "POST",
        body: { body: full, visibility, trade_id: trade?.id ?? null },
      });
      if (r.status === "rejected" || r.status === "unavailable") {
        const key = r.status === "unavailable" ? "unavailable" : String(r.reason ?? "");
        toast.error(REJECTIONS[key] ?? "Your post couldn't be published. Try again.");
        setBusy(false);
        return;
      }
      try {
        window.localStorage.removeItem(DRAFT_KEY);
      } catch {
        /* ignore */
      }
      void qc.invalidateQueries({ queryKey: ["community-posts"] });
      toast.success(visibility === "private" ? "Saved as a private note." : "Posted to the feed.");
      router.push("/academy?tab=feed");
    } catch {
      toast.error("Your post couldn't be published. Your draft is saved.");
      setBusy(false);
    }
  }

  return (
    <PageMotion>
      <div className="mx-auto max-w-5xl ">
        <div className="mb-5 flex items-center justify-between gap-3">
          <Link href="/academy?tab=feed" className="inline-flex items-center gap-1.5 text-sm text-[var(--fg-muted)] hover:text-[var(--fg)]">
            <ArrowLeft className="size-4" aria-hidden /> Feed
          </Link>
          <button
            type="button"
            onClick={() => void submit()}
            disabled={!valid || busy}
            className="hidden h-10 items-center gap-2 rounded-md bg-[var(--accent)] px-5 text-sm font-semibold text-[var(--accent-fg)] disabled:opacity-40 lg:inline-flex"
          >
            <Send className="size-4" aria-hidden /> {busy ? "Posting…" : "Post"}
          </button>
        </div>

        <div className="grid gap-5 lg:grid-cols-[1fr_300px]">
          <div className="min-w-0 space-y-4">
            <div>
              <h1 className="text-2xl font-semibold tracking-tight text-[var(--fg)]">Create a post</h1>
              <p className="mt-1 text-sm text-[var(--fg-muted)]">Ideas, questions and lessons from your trading, shared with QuantForg members.</p>
            </div>

            <fieldset>
              <legend className="mb-2 text-xs font-medium text-[var(--fg-muted)]">Type of post</legend>
              <div className="flex gap-2 overflow-x-auto pb-1 [scrollbar-width:none]">
                {POST_TOPICS.map((t) => (
                  <button
                    key={t.id}
                    type="button"
                    aria-pressed={topic === t.id}
                    onClick={() => setTopic(topic === t.id ? null : t.id)}
                    className={cn(
                      "h-9 shrink-0 rounded-full border px-4 text-sm font-medium transition-colors",
                      topic === t.id
                        ? "border-[var(--accent)] bg-[var(--accent)]/15 text-[var(--accent)]"
                        : "border-[var(--border)] text-[var(--fg-muted)] hover:text-[var(--fg)]",
                    )}
                  >
                    {t.label}
                  </button>
                ))}
              </div>
              {active ? <p className="mt-1.5 text-xs text-[var(--fg-subtle)]">{active.hint}</p> : null}
            </fieldset>

            <div className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] focus-within:border-[var(--accent)]">
              <div className="flex items-center justify-between gap-2 border-b border-[var(--border)] px-4 py-2.5">
                <span className="flex items-center gap-2.5 text-sm">
                  <MyAvatar size={32} />
                  <span className="font-medium text-[var(--fg)]">You</span>
                  {topic ? (
                    <span className="rounded-full bg-[var(--accent)]/15 px-2 py-0.5 text-[11px] font-medium text-[var(--accent)]">{topicLabel(topic)}</span>
                  ) : null}
                </span>
                <div role="tablist" className="flex rounded-md border border-[var(--border)] p-0.5 text-xs">
                  {[
                    { id: false, label: "Write" },
                    { id: true, label: "Preview" },
                  ].map((tab) => (
                    <button
                      key={tab.label}
                      type="button"
                      role="tab"
                      aria-selected={preview === tab.id}
                      onClick={() => setPreview(tab.id)}
                      className={cn(
                        "h-7 rounded px-3 font-medium",
                        preview === tab.id ? "bg-[var(--surface-2)] text-[var(--fg)]" : "text-[var(--fg-muted)]",
                      )}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>
              </div>
              {preview ? (
                <div className="min-h-[220px] whitespace-pre-wrap break-words px-4 py-4 text-sm leading-relaxed text-[var(--fg)]">
                  {body.trim() ? body : <span className="text-[var(--fg-subtle)]">Nothing to preview yet.</span>}
                </div>
              ) : (
                <textarea
                  ref={ref}
                  value={body}
                  onChange={(e) => setBody(e.target.value)}
                  aria-label="Post"
                  placeholder="What's on your mind about gold today?"
                  maxLength={MAX}
                  style={{ outline: "none" }}
                  className="block w-full resize-none bg-transparent px-4 py-4 outline-none focus-visible:outline-none focus-visible:ring-0 text-[15px] leading-relaxed text-[var(--fg)] placeholder:text-[var(--fg-subtle)] focus:outline-none"
                />
              )}
              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--border)] px-4 py-2.5">
                <div className="flex items-center gap-2">
                  {active?.template && !body.trim() ? (
                    <button
                      type="button"
                      onClick={() => {
                        setBody(active.template);
                        setPreview(false);
                        setTimeout(() => ref.current?.focus(), 0);
                      }}
                      className="inline-flex h-8 items-center gap-1.5 rounded-md border border-[var(--border)] px-3 text-xs font-medium text-[var(--fg-muted)] hover:text-[var(--fg)]"
                    >
                      <Sparkles className="size-3.5 text-[var(--accent)]" aria-hidden /> Use {active.label.toLowerCase()} template
                    </button>
                  ) : null}
                  <label className="inline-flex items-center gap-1.5 text-xs text-[var(--fg-muted)]">
                    {visibility === "private" ? <Lock className="size-3.5" aria-hidden /> : <Globe className="size-3.5" aria-hidden />}
                    <span className="sr-only">Who can see it</span>
                    <select
                      value={visibility}
                      onChange={(e) => setVisibility(e.target.value)}
                      className="h-8 rounded-md border border-[var(--border)] bg-transparent px-2 text-xs"
                    >
                      <option value="public">Everyone</option>
                      <option value="private">Only me (private note)</option>
                    </select>
                  </label>
                </div>
                <span className={cn("text-xs tabular-nums", left < 100 ? "text-[var(--warning)]" : "text-[var(--fg-subtle)]")}>{left}</span>
              </div>
            </div>
            <div className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-4">
              {trade ? (
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium text-[var(--fg-muted)]">Trade attached</span>
                    <button type="button" onClick={() => setTrade(null)} className="inline-flex items-center gap-1 text-xs text-[var(--fg-muted)] hover:text-[var(--danger)]">
                      <X className="size-3.5" aria-hidden /> Remove
                    </button>
                  </div>
                  <TradeCard t={trade} />
                </div>
              ) : picking ? (
                <div>
                  <div className="mb-3 flex items-center justify-between">
                    <span className="text-sm font-medium text-[var(--fg)]">Pick a closed trade</span>
                    <button type="button" onClick={() => setPicking(false)} className="text-xs text-[var(--fg-muted)]">
                      Cancel
                    </button>
                  </div>
                  {myTrades.isLoading ? (
                    <div className="h-20 animate-pulse rounded-md bg-[var(--surface-2)]" />
                  ) : (myTrades.data?.trades ?? []).length === 0 ? (
                    <p className="text-sm text-[var(--fg-muted)]">
                      No closed trades yet.{" "}
                      <Link href="/my-journal" className="text-[var(--accent)]">
                        Link your MT5 account
                      </Link>{" "}
                      to share verified trades.
                    </p>
                  ) : (
                    <ul className="max-h-80 space-y-2 overflow-y-auto">
                      {(myTrades.data?.trades ?? []).map((t) => (
                        <li key={t.id}>
                          <button
                            type="button"
                            className="block w-full rounded-lg text-left ring-[var(--accent)] hover:ring-1"
                            onClick={() => {
                              setTrade(t);
                              setPicking(false);
                              if (!topic) setTopic("trade-review");
                            }}
                          >
                            <TradeCard t={t} compact />
                          </button>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              ) : (
                <button type="button" onClick={() => setPicking(true)} className="flex w-full items-center gap-3 text-left">
                  <span className="grid size-10 shrink-0 place-items-center rounded-md bg-[var(--accent)]/15 text-[var(--accent)]">
                    <CandlestickChart className="size-5" aria-hidden />
                  </span>
                  <span className="min-w-0">
                    <span className="block text-sm font-medium text-[var(--fg)]">Attach a trade from your journal</span>
                    <span className="block text-xs text-[var(--fg-muted)]">Shows entry, exit, % and R, verified from your broker. Never your money amounts.</span>
                  </span>
                </button>
              )}
            </div>
            <button
              type="button"
              onClick={() => void submit()}
              disabled={!valid || busy}
              className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-md bg-[var(--accent)] text-sm font-semibold text-[var(--accent-fg)] disabled:opacity-40 lg:hidden"
            >
              <Send className="size-4" aria-hidden /> {busy ? "Posting…" : visibility === "private" ? "Save note" : "Post"}
            </button>
            {restored ? (
              <p className="text-xs text-[var(--fg-subtle)]">
                We restored your unsent draft.{" "}
                <button
                  type="button"
                  className="text-[var(--accent)]"
                  onClick={() => {
                    setBody("");
                    setRestored(false);
                  }}
                >
                  Clear it
                </button>
              </p>
            ) : null}
          </div>

          <aside className="space-y-4">
            <div className="rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-4">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-[var(--fg)]">
                <ShieldCheck className="size-4 text-[var(--accent)]" aria-hidden /> Community rules
              </h2>
              <ul className="mt-3 space-y-2 text-xs leading-relaxed text-[var(--fg-muted)]">
                {RULES.map((r) => (
                  <li key={r} className="flex gap-2">
                    <span className="mt-1.5 size-1 shrink-0 rounded-full bg-[var(--accent)]" aria-hidden />
                    {r}
                  </li>
                ))}
              </ul>
              <p className="mt-3 text-[11px] text-[var(--fg-subtle)]">Posts that break the rules are removed. Posts are opinions, not financial advice.</p>
            </div>
            <div className="hidden rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-4 lg:block">
              <h2 className="flex items-center gap-2 text-sm font-semibold text-[var(--fg)]">
                <Eye className="size-4 text-[var(--accent)]" aria-hidden /> Good posts get answers
              </h2>
              <p className="mt-2 text-xs leading-relaxed text-[var(--fg-muted)]">
                Say the timeframe, the level and your risk. A clear question gets better replies than “buy or sell?”.
              </p>
            </div>
          </aside>
        </div>
      </div>
    </PageMotion>
  );
}
