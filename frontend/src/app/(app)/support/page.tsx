"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  BookOpen,
  Bot,
  ChevronDown,
  CreditCard,
  Headphones,
  LifeBuoy,
  Link2,
  Mail,
  MessageSquare,
  Plus,
  Search,
  Send,
  ShieldCheck,
  UserRound,
} from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useMemo, useState } from "react";
import { toast } from "sonner";
import { PageMotion } from "@/components/desk/motion";
import { PageHeader } from "@/components/layout/page-header";
import { supportDeskApi } from "@/lib/api/endpoints";
import { asList, asRecord, str } from "@/lib/desk";
import { cn } from "@/lib/utils";

const SUPPORT_EMAIL = "support@quantforg.com";

const CATEGORIES = [
  { id: "billing", label: "Billing & payments", icon: CreditCard, hint: "Crypto invoices, renewals, receipts" },
  { id: "mt5", label: "Connect MT5", icon: Link2, hint: "Broker login, EA key, sync" },
  { id: "technical", label: "Robot & app", icon: Bot, hint: "Signals, robot, something broken" },
  { id: "account", label: "My account", icon: UserRound, hint: "Sign in, profile, security" },
] as const;

const CATEGORY_LABEL: Record<string, string> = {
  general: "General",
  billing: "Billing",
  broker: "Broker",
  mt5: "MT5",
  technical: "Robot & app",
  account: "Account",
  feedback: "Feedback",
};

const STATUS: Record<string, { label: string; tone: string }> = {
  open: { label: "Open", tone: "text-[var(--accent)] border-[var(--accent)]/40" },
  escalated: { label: "With a person", tone: "text-[var(--warning)] border-[var(--warning)]/40" },
  in_progress: { label: "In progress", tone: "text-[var(--accent)] border-[var(--accent)]/40" },
  waiting_customer: { label: "Replied", tone: "text-[var(--success)] border-[var(--success)]/40" },
  resolved: { label: "Resolved", tone: "text-[var(--fg-muted)] border-[var(--border)]" },
  closed: { label: "Closed", tone: "text-[var(--fg-muted)] border-[var(--border)]" },
};

const card = "rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)]";
const field =
  "w-full rounded-md border border-[var(--border)] bg-[var(--bg)]/40 px-3 text-sm placeholder:text-[var(--fg-subtle)] focus:border-[var(--accent)] focus:outline-none";

function when(iso: unknown) {
  const d = new Date(str(iso, ""));
  return Number.isNaN(d.getTime())
    ? ""
    : d.toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

function StatusPill({ status }: { status: string }) {
  const s = STATUS[status] ?? { label: status.replace(/_/g, " "), tone: "text-[var(--fg-muted)] border-[var(--border)]" };
  return <span className={cn("shrink-0 rounded-full border px-2 py-0.5 text-[11px] font-medium", s.tone)}>{s.label}</span>;
}

type Article = { id: string; title: string; body: string; steps?: string[]; kind: "guide" | "faq" };

function ArticleList({ items }: { items: Article[] }) {
  const [open, setOpen] = useState<string | null>(null);
  if (!items.length) return null;
  return (
    <div className={cn(card, "divide-y divide-[var(--border)] overflow-hidden")}>
      {items.map((a) => {
        const expanded = open === a.id;
        return (
          <div key={a.id}>
            <button
              type="button"
              aria-expanded={expanded}
              onClick={() => setOpen(expanded ? null : a.id)}
              className="flex w-full items-center justify-between gap-4 px-4 py-3.5 text-left"
            >
              <span className="flex min-w-0 items-center gap-3">
                {a.kind === "guide" ? (
                  <BookOpen className="size-4 shrink-0 text-[var(--accent)]" aria-hidden />
                ) : (
                  <MessageSquare className="size-4 shrink-0 text-[var(--fg-muted)]" aria-hidden />
                )}
                <span className="text-sm font-medium text-[var(--fg)]">{a.title}</span>
              </span>
              <ChevronDown className={cn("size-4 shrink-0 text-[var(--fg-muted)] transition-transform", expanded && "rotate-180")} />
            </button>
            {expanded ? (
              <div className="px-4 pb-4 pl-11 text-sm leading-relaxed text-[var(--fg-muted)]">
                {a.body ? <p>{a.body}</p> : null}
                {a.steps?.length ? (
                  <ol className="mt-2 list-decimal space-y-1 pl-5">
                    {a.steps.map((s) => (
                      <li key={s}>{s}</li>
                    ))}
                  </ol>
                ) : null}
              </div>
            ) : null}
          </div>
        );
      })}
    </div>
  );
}

function NewTicket({
  initialCategory,
  aiSessionId,
  onCancel,
  onCreated,
}: {
  initialCategory: string;
  aiSessionId?: string;
  onCancel: () => void;
  onCreated: (id: string) => void;
}) {
  const qc = useQueryClient();
  const [category, setCategory] = useState(initialCategory);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const create = useMutation({
    mutationFn: () => supportDeskApi.createTicket({ subject, body, category, ai_session_id: aiSessionId }),
    onSuccess: (data) => {
      toast.success("Ticket sent. We'll reply here and by email.");
      void qc.invalidateQueries({ queryKey: ["support-desk", "tickets"] });
      onCreated(str(data.id, ""));
    },
    onError: () => toast.error("We couldn't send your ticket. Please try again."),
  });
  const valid = subject.trim().length >= 3 && body.trim().length >= 10;
  return (
    <div className={cn(card, "p-4 sm:p-6")}>
      <button type="button" onClick={onCancel} className="mb-4 inline-flex items-center gap-1.5 text-sm text-[var(--fg-muted)] hover:text-[var(--fg)]">
        <ArrowLeft className="size-4" aria-hidden /> Back
      </button>
      <h2 className="text-lg font-semibold text-[var(--fg)]">Contact support</h2>
      <p className="mt-1 text-sm text-[var(--fg-muted)]">A person reads every ticket. You&apos;ll get the reply here, by email and on Telegram if it&apos;s linked.</p>
      <form
        className="mt-5 space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          if (valid) create.mutate();
        }}
      >
        <fieldset>
          <legend className="mb-2 text-xs font-medium text-[var(--fg-muted)]">What is it about?</legend>
          <div className="flex flex-wrap gap-2">
            {["billing", "mt5", "technical", "account", "general", "feedback"].map((c) => (
              <button
                key={c}
                type="button"
                aria-pressed={category === c}
                onClick={() => setCategory(c)}
                className={cn(
                  "h-9 rounded-full border px-3.5 text-xs font-medium",
                  category === c ? "border-[var(--accent)] bg-[var(--accent)]/15 text-[var(--accent)]" : "border-[var(--border)] text-[var(--fg-muted)]",
                )}
              >
                {CATEGORY_LABEL[c]}
              </button>
            ))}
          </div>
        </fieldset>
        <label className="block">
          <span className="mb-1.5 block text-xs font-medium text-[var(--fg-muted)]">Subject</span>
          <input value={subject} onChange={(e) => setSubject(e.target.value)} maxLength={140} placeholder="e.g. My payment is still confirming" className={cn(field, "h-11")} />
        </label>
        <label className="block">
          <span className="mb-1.5 block text-xs font-medium text-[var(--fg-muted)]">Message</span>
          <textarea
            value={body}
            onChange={(e) => setBody(e.target.value)}
            maxLength={4000}
            placeholder="Tell us what happened and what you expected. For payments, add the invoice number."
            className={cn(field, "min-h-36 py-2.5")}
          />
          <span className="mt-1 flex justify-between text-[11px] text-[var(--fg-subtle)]">
            <span>Never share your passwords or seed phrases. We will never ask for them.</span>
            <span className="tabular-nums">{body.length}/4000</span>
          </span>
        </label>
        <button
          type="submit"
          disabled={!valid || create.isPending}
          className="inline-flex h-11 w-full items-center justify-center gap-2 rounded-md bg-[var(--accent)] px-5 text-sm font-semibold text-[var(--accent-fg)] disabled:opacity-40 sm:w-auto"
        >
          <Send className="size-4" aria-hidden /> {create.isPending ? "Sending…" : "Send ticket"}
        </button>
      </form>
    </div>
  );
}

function Thread({ id, onBack }: { id: string; onBack: () => void }) {
  const qc = useQueryClient();
  const [reply, setReply] = useState("");
  const q = useQuery({
    queryKey: ["support-desk", "ticket", id],
    queryFn: () => supportDeskApi.ticket(id),
    refetchInterval: 20_000,
  });
  const t = asRecord(q.data);
  const messages = asList(t.messages).map(asRecord);
  const refresh = () => {
    void qc.invalidateQueries({ queryKey: ["support-desk", "ticket", id] });
    void qc.invalidateQueries({ queryKey: ["support-desk", "tickets"] });
  };
  const send = useMutation({
    mutationFn: () => supportDeskApi.postMessage(id, reply),
    onSuccess: () => {
      setReply("");
      refresh();
    },
    onError: () => toast.error("Message not sent. Try again."),
  });
  const human = useMutation({
    mutationFn: () => supportDeskApi.requestHuman(id),
    onSuccess: () => {
      toast.success("A person from our team will take over.");
      refresh();
    },
  });
  const status = str(t.status, "open");
  const closed = status === "closed" || status === "resolved";
  return (
    <div className={cn(card, "flex flex-col p-4 sm:p-6")}>
      <button type="button" onClick={onBack} className="mb-4 inline-flex items-center gap-1.5 self-start text-sm text-[var(--fg-muted)] hover:text-[var(--fg)]">
        <ArrowLeft className="size-4" aria-hidden /> All tickets
      </button>
      {q.isLoading ? (
        <div className="h-40 animate-pulse rounded-md bg-[var(--surface-2)]" />
      ) : t.ok === false ? (
        <p className="text-sm text-[var(--fg-muted)]">This ticket could not be found.</p>
      ) : (
        <>
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <h2 className="text-lg font-semibold text-[var(--fg)]">{str(t.subject)}</h2>
              <p className="text-xs text-[var(--fg-muted)]">
                {CATEGORY_LABEL[str(t.category, "general")] ?? "General"} · opened {when(t.created_at)} · #{str(t.id).slice(-6).toUpperCase()}
              </p>
            </div>
            <StatusPill status={status} />
          </div>
          {t.human_agent_connected === true ? (
            <p className="mt-3 flex items-center gap-2 rounded-md bg-[var(--success)]/10 px-3 py-2 text-xs text-[var(--success)]">
              <Headphones className="size-4" aria-hidden /> A person from QuantForg is handling this ticket.
            </p>
          ) : t.human_requested === true ? (
            <p className="mt-3 flex items-center gap-2 rounded-md bg-[var(--warning)]/10 px-3 py-2 text-xs text-[var(--warning)]">
              <Headphones className="size-4" aria-hidden /> You asked for a person. Someone will join shortly.
            </p>
          ) : null}
          <ul className="mt-4 space-y-3">
            {messages.map((m) => {
              const mine = str(m.role) === "customer";
              return (
                <li key={str(m.id)} className={cn("flex", mine ? "justify-end" : "justify-start")}>
                  <div
                    className={cn(
                      "max-w-[85%] rounded-2xl px-4 py-2.5 text-sm",
                      mine ? "rounded-br-md bg-[var(--accent)] text-[var(--accent-fg)]" : "rounded-bl-md border border-[var(--border)] bg-[var(--surface-2)] text-[var(--fg)]",
                    )}
                  >
                    {!mine ? <p className="mb-0.5 text-[11px] font-semibold text-[var(--accent)]">QuantForg support</p> : null}
                    <p className="whitespace-pre-wrap break-words leading-relaxed">{str(m.body)}</p>
                    <p className={cn("mt-1 text-[10px]", mine ? "text-[var(--accent-fg)]/70" : "text-[var(--fg-subtle)]")}>{when(m.at)}</p>
                  </div>
                </li>
              );
            })}
          </ul>
          <form
            className="mt-5 flex items-end gap-2 border-t border-[var(--border)] pt-4"
            onSubmit={(e) => {
              e.preventDefault();
              if (reply.trim()) send.mutate();
            }}
          >
            <textarea
              value={reply}
              onChange={(e) => setReply(e.target.value)}
              placeholder={closed ? "Write to reopen this ticket…" : "Write a reply…"}
              maxLength={4000}
              rows={2}
              className={cn(field, "min-h-11 flex-1 resize-none py-2.5")}
            />
            <button
              type="submit"
              aria-label="Send reply"
              disabled={!reply.trim() || send.isPending}
              className="grid size-11 shrink-0 place-items-center rounded-md bg-[var(--accent)] text-[var(--accent-fg)] disabled:opacity-40"
            >
              <Send className="size-4" />
            </button>
          </form>
          {!closed && t.human_requested !== true && t.human_agent_connected !== true ? (
            <button
              type="button"
              disabled={human.isPending}
              onClick={() => human.mutate()}
              className="mt-3 inline-flex items-center gap-1.5 self-start text-xs font-medium text-[var(--accent)]"
            >
              <Headphones className="size-3.5" aria-hidden /> Talk to a person
            </button>
          ) : null}
        </>
      )}
    </div>
  );
}

function SupportHome() {
  const router = useRouter();
  const params = useSearchParams();
  const ticketId = params.get("ticket");
  const view = ticketId ? "thread" : params.get("new") !== null ? "new" : "home";
  const go = (q: string) => router.push(`/support${q}`, { scroll: true });

  const [search, setSearch] = useState("");
  const [aiSessionId, setAiSessionId] = useState<string | undefined>();
  const [answer, setAnswer] = useState<string | null>(null);

  const guides = useQuery({ queryKey: ["support-desk", "guides"], queryFn: supportDeskApi.guides, staleTime: 10 * 60_000 });
  const faq = useQuery({ queryKey: ["support-desk", "faq"], queryFn: supportDeskApi.faq, staleTime: 10 * 60_000 });
  const ticketsQ = useQuery({ queryKey: ["support-desk", "tickets"], queryFn: supportDeskApi.tickets, refetchInterval: 60_000 });
  const ask = useMutation({
    mutationFn: (message: string) => supportDeskApi.aiChat(message, aiSessionId),
    onSuccess: (data) => {
      const sid = str(data.ai_session_id, "");
      if (sid) setAiSessionId(sid);
      setAnswer(str(data.answer, ""));
    },
    onError: () => setAnswer(null),
  });

  const articles = useMemo<Article[]>(() => {
    const g = asList(guides.data?.items).map((row) => {
      const r = asRecord(row);
      return { id: `g-${str(r.id)}`, title: str(r.title), body: str(r.summary), steps: asList(r.steps).map((x) => str(x)), kind: "guide" as const };
    });
    const f = asList(faq.data?.items).map((row, i) => {
      const r = asRecord(row);
      return { id: `f-${i}`, title: str(r.question), body: str(r.answer), kind: "faq" as const };
    });
    return [...g, ...f];
  }, [guides.data, faq.data]);

  const term = search.trim().toLowerCase();
  const shown = term
    ? articles.filter((a) => `${a.title} ${a.body} ${(a.steps ?? []).join(" ")}`.toLowerCase().includes(term))
    : articles.slice(0, 8);
  const tickets = asList(ticketsQ.data?.tickets).map(asRecord);

  if (view === "thread" && ticketId) return <Thread id={ticketId} onBack={() => go("")} />;
  if (view === "new")
    return (
      <NewTicket
        initialCategory={params.get("new") || "general"}
        aiSessionId={aiSessionId}
        onCancel={() => go("")}
        onCreated={(id) => go(id ? `?ticket=${encodeURIComponent(id)}` : "")}
      />
    );

  return (
    <div className="space-y-6">
      <section className={cn(card, "p-4 sm:p-6")}>
        <h2 className="text-lg font-semibold text-[var(--fg)] sm:text-xl">How can we help?</h2>
        <form
          className="mt-3 flex gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (term.length >= 3) ask.mutate(search.trim());
          }}
        >
          <label className="relative flex-1">
            <span className="sr-only">Search help</span>
            <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-[var(--fg-subtle)]" aria-hidden />
            <input
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setAnswer(null);
              }}
              placeholder="Search or ask a question, e.g. “payment confirming”"
              className={cn(field, "h-11 pl-9")}
            />
          </label>
          <button
            type="submit"
            disabled={term.length < 3 || ask.isPending}
            className="h-11 shrink-0 rounded-md bg-[var(--accent)] px-4 text-sm font-semibold text-[var(--accent-fg)] disabled:opacity-40"
          >
            {ask.isPending ? "…" : "Ask"}
          </button>
        </form>
        {answer ? (
          <div className="mt-3 rounded-md border border-[var(--accent)]/30 bg-[var(--accent)]/5 p-3 text-sm">
            <p className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-[var(--accent)]">
              <Bot className="size-3.5" aria-hidden /> Answer from the help center
            </p>
            <p className="whitespace-pre-wrap leading-relaxed text-[var(--fg)]">{answer}</p>
            <p className="mt-2 text-xs text-[var(--fg-muted)]">
              Not solved?{" "}
              <button type="button" onClick={() => go("?new=general")} className="font-medium text-[var(--accent)]">
                Contact a person
              </button>
            </p>
          </div>
        ) : null}
        <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-4">
          {CATEGORIES.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => go(`?new=${c.id}`)}
              className="flex min-w-0 flex-col items-start gap-2 rounded-md border border-[var(--border)] p-3 text-left transition-colors hover:border-[var(--accent)]"
            >
              <c.icon className="size-5 text-[var(--accent)]" aria-hidden />
              <span className="text-sm font-medium text-[var(--fg)]">{c.label}</span>
              <span className="line-clamp-2 text-[11px] text-[var(--fg-muted)]">{c.hint}</span>
            </button>
          ))}
        </div>
      </section>

      <section>
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-[var(--fg)]">My tickets</h3>
          <button type="button" onClick={() => go("?new=general")} className="inline-flex items-center gap-1 text-sm font-medium text-[var(--accent)]">
            <Plus className="size-4" aria-hidden /> New ticket
          </button>
        </div>
        {ticketsQ.isLoading ? (
          <div className="h-16 animate-pulse rounded-[var(--radius-os)] bg-[var(--surface-2)]" />
        ) : tickets.length === 0 ? (
          <div className={cn(card, "flex items-center gap-3 p-4 text-sm text-[var(--fg-muted)]")}>
            <LifeBuoy className="size-5 shrink-0 text-[var(--accent)]" aria-hidden />
            No tickets yet. When you contact us, the conversation appears here.
          </div>
        ) : (
          <ul className={cn(card, "divide-y divide-[var(--border)] overflow-hidden")}>
            {tickets.map((t) => {
              const msgs = asList(t.messages).map(asRecord);
              const last = msgs[msgs.length - 1];
              return (
                <li key={str(t.id)}>
                  <button type="button" onClick={() => go(`?ticket=${encodeURIComponent(str(t.id))}`)} className="flex w-full items-center gap-3 px-4 py-3 text-left hover:bg-[var(--surface-2)]">
                    <span className="min-w-0 flex-1">
                      <span className="block truncate text-sm font-medium text-[var(--fg)]">{str(t.subject)}</span>
                      <span className="block truncate text-xs text-[var(--fg-muted)]">
                        {last ? `${str(last.role) === "customer" ? "You" : "Support"}: ${str(last.body)}` : CATEGORY_LABEL[str(t.category, "general")]}
                      </span>
                    </span>
                    <span className="flex shrink-0 flex-col items-end gap-1">
                      <StatusPill status={str(t.status, "open")} />
                      <span className="text-[10px] text-[var(--fg-subtle)]">{when(t.updated_at || t.created_at)}</span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </section>

      <section>
        <h3 className="mb-2 text-sm font-semibold text-[var(--fg)]">{term ? `Results for “${search.trim()}”` : "Popular answers"}</h3>
        {guides.isLoading || faq.isLoading ? (
          <div className="h-32 animate-pulse rounded-[var(--radius-os)] bg-[var(--surface-2)]" />
        ) : shown.length ? (
          <ArticleList items={shown} />
        ) : (
          <p className={cn(card, "p-4 text-sm text-[var(--fg-muted)]")}>
            Nothing matches yet. Press Ask for an answer, or{" "}
            <button type="button" onClick={() => go("?new=general")} className="font-medium text-[var(--accent)]">
              contact support
            </button>
            .
          </p>
        )}
      </section>

      <section className="grid gap-3 sm:grid-cols-2">
        <a href={`mailto:${SUPPORT_EMAIL}`} className={cn(card, "flex items-center gap-3 p-4 hover:border-[var(--accent)]")}>
          <Mail className="size-5 text-[var(--accent)]" aria-hidden />
          <span>
            <span className="block text-sm font-medium text-[var(--fg)]">Email us</span>
            <span className="text-xs text-[var(--fg-muted)]">{SUPPORT_EMAIL}</span>
          </span>
        </a>
        <Link href="/get-started" className={cn(card, "flex items-center gap-3 p-4 hover:border-[var(--accent)]")}>
          <BookOpen className="size-5 text-[var(--accent)]" aria-hidden />
          <span>
            <span className="block text-sm font-medium text-[var(--fg)]">Getting started guide</span>
            <span className="text-xs text-[var(--fg-muted)]">Set up your account step by step</span>
          </span>
        </Link>
      </section>
      <p className="flex items-center gap-1.5 text-[11px] text-[var(--fg-subtle)]">
        <ShieldCheck className="size-3.5" aria-hidden /> Support can explain and fix your account, but never places trades or asks for passwords.
      </p>
    </div>
  );
}

export default function SupportPage() {
  return (
    <PageMotion>
      <PageHeader eyebrow="Help center" title="Support" description="Answers in seconds, and a real person when you need one." />
      <Suspense fallback={null}>
        <SupportHome />
      </Suspense>
    </PageMotion>
  );
}
