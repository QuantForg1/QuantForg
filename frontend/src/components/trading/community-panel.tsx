"use client";

import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  BadgeCheck,
  ThumbsUp,
  Flag,
  GraduationCap,
  LineChart,
  MessageSquare,
  MessageSquareWarning,
  Plus,
  ShieldCheck,
  Trash2,
  Trophy,
  UserX,
} from "lucide-react";
import { ReasonDialog } from "@/components/admin/reason-dialog";
import { TradeCard, type SharedTrade } from "@/components/community/trade-card";
import { UserAvatar } from "@/components/profile/user-avatar";
import { OutlookView, type Outlook } from "@/components/growth/outlook-view";
import { growthApi, type Competition } from "@/lib/growth/api";
import { splitTopic, topicLabel } from "@/lib/community/post-topics";
import { cn } from "@/lib/utils";
import { PageHeader } from "@/components/layout/page-header";
import { DeskQueryState } from "@/components/desk/query-state";
import { ApiError, apiFetch } from "@/lib/api/client";
import Link from "next/link";
import { CourseSummary, LEVEL_LABEL, formatMinutes } from "@/lib/courses/types";

type Author = { handle: string; name?: string | null; avatar_url?: string | null } | null;

type Comment = {
  comment_id: string;
  author_id: string;
  author?: Author;
  body: string;
  created_at?: string | null;
  mine?: boolean;
  can_delete?: boolean;
};

type Post = {
  post_id: string;
  author_id: string;
  body: string;
  visibility: string;
  created_at?: string | null;
  mine?: boolean;
  can_delete?: boolean;
  comments?: Comment[];
  author?: Author;
  trade?: SharedTrade | null;
  likes?: { count: number; mine: boolean };
  following_author?: boolean;
};

type Feed = { available?: boolean; is_moderator?: boolean; posts?: Post[]; following?: string[] };

type Report = {
  report_id: string;
  target_type: string;
  reason: string;
  content?: string | null;
  reports_on_target?: number;
};

function who(id: string, mine?: boolean, author?: Author) {
  if (mine) return "You";
  if (author) return author.name?.trim() || `@${author.handle}`;
  return `Member ${id.slice(0, 6).toUpperCase()}`;
}

function when(iso?: string | null) {
  if (!iso) return "";
  const d = new Date(iso);
  return Number.isNaN(d.getTime())
    ? ""
    : d.toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" });
}

const REJECTIONS: Record<string, string> = {
  rate_limited: "You're posting too fast. Please wait a little.",
  invalid_post: "Posts must be 1 to 2,000 characters.",
  invalid_comment: "Comments must be 1 to 1,000 characters.",
  forbidden: "You can't change this.",
  not_found: "This post is no longer available.",
};

function answer(r: Record<string, unknown>, ok: string) {
  return r.status === "rejected" ? (REJECTIONS[String(r.reason)] ?? "That didn't work.") : ok;
}

function ModerationQueue() {
  const q = useQuery({
    queryKey: ["community-moderation"],
    queryFn: () => apiFetch<{ reports?: Report[] }>("/community/moderation/reports"),
    retry: false,
    refetchInterval: 60_000,
  });
  if (q.error instanceof ApiError && q.error.status === 403) return null;
  if (!q.data) return null;
  const reports = q.data.reports ?? [];
  const decide = (id: string, action: "remove" | "dismiss") =>
    void apiFetch(`/community/moderation/reports/${id}`, { method: "POST", body: { action } }).then(() =>
      q.refetch(),
    );
  return (
    <section className="rounded-xl border border-[color-mix(in_srgb,var(--warning)_45%,var(--border))] p-4">
      <h2 className="flex items-center gap-2 text-sm font-semibold">
        <ShieldCheck className="h-4 w-4 text-[var(--warning)]" /> Moderation queue ({reports.length})
      </h2>
      {reports.length === 0 ? (
        <p className="mt-2 text-sm text-[var(--fg-muted)]">No open reports.</p>
      ) : (
        <ul className="mt-3 space-y-3">
          {reports.map((r) => (
            <li key={r.report_id} className="rounded-lg bg-[var(--surface-2)] p-3 text-sm">
              <p className="text-xs text-[var(--fg-muted)]">
                Reported {r.target_type} · {r.reports_on_target ?? 1} report(s) · reason: {r.reason}
              </p>
              <p className="mt-1 break-words">{r.content ?? "(content already removed)"}</p>
              <div className="mt-2 flex gap-2">
                <button
                  type="button"
                  onClick={() => decide(r.report_id, "remove")}
                  className="rounded-md bg-[var(--danger)] px-3 py-1.5 text-xs font-semibold text-white"
                >
                  Remove content
                </button>
                <button
                  type="button"
                  onClick={() => decide(r.report_id, "dismiss")}
                  className="rounded-md border border-[var(--border)] px-3 py-1.5 text-xs"
                >
                  Dismiss
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

function FeedCourses() {
  const courses = useQuery({
    queryKey: ["feed-courses"],
    queryFn: () => apiFetch<{ courses: CourseSummary[] }>("/courses", { auth: false }),
  });
  const items = (courses.data?.courses ?? []).slice(0, 3);
  return (
    <section className="rounded-xl border border-[var(--border)] p-5" aria-labelledby="feed-courses">
      <div className="flex items-baseline justify-between gap-3">
        <h2 id="feed-courses" className="text-sm font-semibold">
          Courses
        </h2>
        <Link href="/courses" className="text-sm text-[var(--accent)]">
          All courses
        </Link>
      </div>
      {courses.isLoading ? (
        <p className="mt-3 text-sm text-[var(--fg-muted)]">Loading courses…</p>
      ) : items.length === 0 ? (
        <p className="mt-3 text-sm text-[var(--fg-muted)]">The first courses are being written. Check back soon.</p>
      ) : (
        <ul className="mt-3 grid gap-3 sm:grid-cols-3">
          {items.map((c) => (
            <li key={c.id}>
              <Link
                href={`/courses/${c.slug}`}
                className="block h-full rounded-lg border border-[var(--border)] p-3 hover:border-[var(--accent)]"
              >
                <p className="text-xs text-[var(--accent)]">{LEVEL_LABEL[c.level]}</p>
                <p className="mt-1 text-sm font-medium">{c.title}</p>
                <p className="mt-2 text-xs text-[var(--fg-muted)]">
                  {c.lesson_count} lessons · {formatMinutes(c.total_minutes)} · Free
                </p>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

type StreamItem =
  | { kind: "post"; at: number; post: Post }
  | { kind: "course"; at: number; course: CourseSummary }
  | { kind: "outlook"; at: number; outlook: Outlook }
  | { kind: "competition"; at: number; competition: Competition };

type Filter = "all" | "following" | "post" | "course" | "outlook";

const FILTERS: { id: Filter; label: string }[] = [
  { id: "all", label: "Everything" },
  { id: "following", label: "Following" },
  { id: "post", label: "Members" },
  { id: "course", label: "Courses" },
  { id: "outlook", label: "Outlooks" },
];

const ts = (iso?: string | null) => {
  const t = iso ? Date.parse(iso) : NaN;
  return Number.isNaN(t) ? 0 : t;
};

function Avatar({ id, mine }: { id: string; mine?: boolean }) {
  const hue = [...id].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 360, 7);
  return (
    <span
      aria-hidden
      className="grid size-9 shrink-0 place-items-center rounded-full text-xs font-semibold text-white"
      style={{ background: mine ? "var(--accent)" : `hsl(${hue} 45% 38%)` }}
    >
      {mine ? "YOU" : id.slice(0, 2).toUpperCase()}
    </span>
  );
}

function SystemBadge({ icon: Icon, label }: { icon: typeof GraduationCap; label: string }) {
  return (
    <span className="flex items-center gap-2.5">
      <span className="grid size-9 shrink-0 place-items-center rounded-full bg-[var(--accent)]/15 text-[var(--accent)]">
        <Icon className="size-4" aria-hidden />
      </span>
      <span className="text-xs">
        <span className="block font-semibold text-[var(--fg)]">QuantForg</span>
        <span className="text-[var(--fg-muted)]">{label}</span>
      </span>
    </span>
  );
}

const card = "rounded-[var(--radius-os)] border border-[var(--border)] bg-[var(--bg-elevated)] p-4 sm:p-5";

function CourseCard({ c }: { c: CourseSummary }) {
  return (
    <article className={card}>
      <div className="flex items-center justify-between gap-2">
        <SystemBadge icon={GraduationCap} label={`Academy · ${when(c.updated_at)}`} />
        <span className="rounded-full border border-[var(--border)] px-2 py-0.5 text-[11px] text-[var(--fg-muted)]">
          {LEVEL_LABEL[c.level]}
        </span>
      </div>
      <h3 className="mt-3 text-base font-semibold text-[var(--fg)]">{c.title}</h3>
      <p className="mt-1 text-sm leading-relaxed text-[var(--fg-muted)]">{c.summary}</p>
      <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
        <span className="text-xs text-[var(--fg-subtle)]">
          {c.lesson_count} lessons · {formatMinutes(c.total_minutes)} · Free with a certificate
        </span>
        <Link
          href={`/courses/${c.slug}`}
          className="inline-flex h-9 items-center gap-1.5 rounded-md bg-[var(--accent)] px-3 text-xs font-semibold text-[var(--accent-fg)]"
        >
          Start course <ArrowRight className="size-3.5" aria-hidden />
        </Link>
      </div>
    </article>
  );
}

function monthName(m: string) {
  const d = new Date(`${m}-01T00:00:00Z`);
  return Number.isNaN(d.getTime()) ? m : d.toLocaleDateString(undefined, { month: "long", year: "numeric", timeZone: "UTC" });
}

function CompetitionCard({ c }: { c: Competition }) {
  const month = monthName(c.month);
  const leader = c.rows.find((r) => r.rank === 1);
  return (
    <article className={card}>
      <SystemBadge icon={Trophy} label={`Monthly demo competition · ${month}`} />
      <p className="mt-3 text-sm text-[var(--fg)]">
        {c.open_for_entries
          ? `Entries are open: ${c.entries} trader${c.entries === 1 ? "" : "s"} so far. Trade a demo account, keep drawdown under ${c.rules.max_drawdown_pct}% and place at least ${c.rules.min_trades} trades.`
          : `Entries for ${month} are closed. ${c.entries} traders are competing.`}
        {leader ? ` Current leader: ${leader.display_name} (${leader.return_pct.toFixed(1)}%).` : ""}
      </p>
      <Link href="/competitions" className="mt-3 inline-flex items-center gap-1.5 text-sm font-medium text-[var(--accent)]">
        {c.open_for_entries ? "Join with a demo account" : "See the leaderboard"} <ArrowRight className="size-3.5" aria-hidden />
      </Link>
    </article>
  );
}

export function CommunityPanel({ embedded = false, stream = false }: { embedded?: boolean; stream?: boolean } = {}) {
  const posts = useQuery({
    queryKey: ["community-posts"],
    queryFn: () => apiFetch<Feed>("/community/posts"),
    retry: false,
  });
  const courses = useQuery({
    queryKey: ["courses-catalog"],
    queryFn: () => apiFetch<{ courses: CourseSummary[] }>("/courses", { auth: false }),
    enabled: stream,
  });
  const outlooks = useQuery({
    queryKey: ["outlook"],
    queryFn: () => apiFetch<{ outlooks: Outlook[] }>("/outlook", { auth: false }),
    enabled: stream,
    staleTime: 10 * 60_000,
  });
  const competition = useQuery({
    queryKey: ["growth", "competition"],
    queryFn: growthApi.competition,
    enabled: stream,
    retry: false,
  });
  const [notice, setNotice] = useState("");
  const [filter, setFilter] = useState<Filter>("all");
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [reporting, setReporting] = useState<{ type: "post" | "comment"; id: string } | null>(null);
  const [deleting, setDeleting] = useState<string | null>(null);
  const disabled = posts.error instanceof ApiError && posts.error.status === 404;
  const refresh = () => void posts.refetch();
  const act = (path: string, init: { method: string; body?: unknown }, ok: string) =>
    void apiFetch<Record<string, unknown>>(path, init)
      .then((r) => {
        setNotice(answer(r, ok));
        refresh();
      })
      .catch(() => setNotice("That didn't work. Try again."));

  const items = useMemo<StreamItem[]>(() => {
    const out: StreamItem[] = (posts.data?.posts ?? []).map((post) => ({ kind: "post", at: ts(post.created_at), post }));
    if (stream) {
      for (const c of courses.data?.courses ?? []) out.push({ kind: "course", at: ts(c.updated_at), course: c });
      for (const o of (outlooks.data?.outlooks ?? []).slice(0, 4))
        out.push({ kind: "outlook", at: ts(o.generated_at), outlook: o });
      const comp = competition.data;
      if (comp && comp.enabled !== false && (comp.open_for_entries || comp.live))
        out.push({ kind: "competition", at: Date.now() - 6 * 3600_000, competition: comp });
    }
    return out.sort((a, b) => b.at - a.at);
  }, [posts.data, courses.data, outlooks.data, competition.data, stream]);
  const followingIds = new Set(posts.data?.following ?? []);
  const shown = items.filter(
    (it) =>
      filter === "all" ||
      it.kind === filter ||
      (filter === "following" && it.kind === "post" && (followingIds.has(it.post.author_id) || !!it.post.mine)),
  );
  const memberCount = items.filter((i) => i.kind === "post").length;

  return (
    <div className="qf-desk min-w-0 space-y-4 overflow-x-hidden">
      {embedded ? null : (
        <PageHeader
          eyebrow="Account"
          title="Feed"
          description="Talk gold trading with other QuantForg members. Be respectful: no spam, no promotions, no promises of profit."
        />
      )}
      {embedded ? null : <FeedCourses />}
      <DeskQueryState
        isLoading={posts.isLoading}
        isError={posts.isError && !disabled}
        errorMessage="The community feed could not be loaded."
        onRetry={refresh}
        isEmpty={disabled || posts.data?.available === false}
        empty={{
          icon: MessageSquareWarning,
          title: disabled ? "Feed is not available yet" : "The feed is unavailable right now",
          description: "Please try again later.",
        }}
      >
        <ModerationQueue />
        {notice ? (
          <p className="text-sm" role="status">
            {notice}
          </p>
        ) : null}

        <div className="flex items-center gap-3">
        {stream ? (
          <div role="radiogroup" aria-label="Show" className="flex min-w-0 flex-1 gap-2 overflow-x-auto [scrollbar-width:none]">
            {FILTERS.map((f) => (
              <button
                key={f.id}
                type="button"
                role="radio"
                aria-checked={filter === f.id}
                onClick={() => setFilter(f.id)}
                className={cn(
                  "h-8 shrink-0 rounded-full border px-3.5 text-xs font-medium transition-colors",
                  filter === f.id
                    ? "border-[var(--accent)] bg-[var(--accent)]/15 text-[var(--accent)]"
                    : "border-[var(--border)] text-[var(--fg-muted)] hover:text-[var(--fg)]",
                )}
              >
                {f.label}
              </button>
            ))}
          </div>
        ) : (
          <span className="flex-1" />
        )}
          <Link
            href="/academy/post"
            className="inline-flex h-9 shrink-0 items-center gap-1.5 rounded-full bg-[var(--accent)] px-4 text-sm font-semibold text-[var(--accent-fg)] shadow-sm hover:opacity-90"
          >
            <Plus className="size-4" aria-hidden /> Post
          </Link>
        </div>

        <ul className="space-y-3">
          {shown.map((it) => {
            if (it.kind === "course") return <li key={`c-${it.course.id}`}><CourseCard c={it.course} /></li>;
            if (it.kind === "competition") return <li key="comp"><CompetitionCard c={it.competition} /></li>;
            if (it.kind === "outlook")
              return (
                <li key={`o-${it.outlook.week}`} className="space-y-2">
                  <SystemBadge icon={LineChart} label={`Weekly gold outlook · ${when(it.outlook.generated_at)}`} />
                  <OutlookView o={it.outlook} compact />
                </li>
              );
            const post = it.post;
            return (
              <li key={post.post_id} className={cn(card, "text-sm")}>
                <div className="flex items-start justify-between gap-2">
                  <span className="flex min-w-0 items-center gap-2.5">
                    {post.author?.avatar_url && !post.mine ? (
                      <UserAvatar name={who(post.author_id, false, post.author)} src={post.author.avatar_url} size={36} />
                    ) : (
                      <Avatar id={post.author_id} mine={post.mine} />
                    )}
                    <span className="min-w-0 text-xs">
                      <span className="flex min-w-0 items-center gap-1.5">
                        {post.author && !post.mine ? (
                          <Link href={`/t/${post.author.handle}`} className="truncate font-semibold text-[var(--fg)] hover:underline">
                            {who(post.author_id, false, post.author)}
                          </Link>
                        ) : (
                          <span className="truncate font-semibold text-[var(--fg)]">{who(post.author_id, post.mine)}</span>
                        )}
                        {post.author && !post.mine ? (
                          <BadgeCheck className="size-3.5 shrink-0 text-[var(--accent)]" aria-label="Public trader profile" />
                        ) : null}
                        {!post.mine ? (
                          <button
                            type="button"
                            onClick={() =>
                              act(
                                `/community/follows/${post.author_id}`,
                                { method: post.following_author ? "DELETE" : "POST" },
                                post.following_author ? "Unfollowed." : "Following. Their posts show under Following.",
                              )
                            }
                            className={cn(
                              "shrink-0 rounded-full px-2 py-0.5 text-[11px] font-medium",
                              post.following_author
                                ? "border border-[var(--border)] text-[var(--fg-muted)]"
                                : "bg-[var(--accent)]/15 text-[var(--accent)]",
                            )}
                          >
                            {post.following_author ? "Following" : "Follow"}
                          </button>
                        ) : null}
                      </span>
                      <span className="text-[var(--fg-muted)]">
                        {when(post.created_at)}
                        {post.visibility === "private" ? " · only you" : ""}
                      </span>
                    </span>
                  </span>
                  <span className="flex shrink-0 gap-1 text-xs text-[var(--fg-muted)]">
                    {!post.mine ? (
                      <>
                        <button
                          type="button"
                          aria-label="Report post"
                          className="grid size-8 place-items-center rounded-md hover:bg-[var(--surface-2)] hover:text-[var(--fg)]"
                          onClick={() => setReporting({ type: "post", id: post.post_id })}
                        >
                          <Flag className="size-3.5" />
                        </button>
                        <button
                          type="button"
                          aria-label="Block member"
                          className="grid size-8 place-items-center rounded-md hover:bg-[var(--surface-2)] hover:text-[var(--fg)]"
                          onClick={() =>
                            act(
                              "/community/blocks",
                              { method: "POST", body: { user_id: post.author_id } },
                              "Blocked. You won't see this member any more.",
                            )
                          }
                        >
                          <UserX className="size-3.5" />
                        </button>
                      </>
                    ) : null}
                    {post.can_delete ? (
                      deleting === post.post_id ? (
                        <span className="flex items-center gap-1">
                          <button
                            type="button"
                            className="h-8 rounded-md bg-[var(--danger)] px-2.5 font-semibold text-white"
                            onClick={() => {
                              setDeleting(null);
                              act(`/community/posts/${post.post_id}`, { method: "DELETE" }, "Post deleted.");
                            }}
                          >
                            Delete
                          </button>
                          <button type="button" className="h-8 rounded-md px-2" onClick={() => setDeleting(null)}>
                            Cancel
                          </button>
                        </span>
                      ) : (
                        <button
                          type="button"
                          aria-label="Delete post"
                          className="grid size-8 place-items-center rounded-md hover:bg-[var(--surface-2)] hover:text-[var(--danger)]"
                          onClick={() => setDeleting(post.post_id)}
                        >
                          <Trash2 className="size-3.5" />
                        </button>
                      )
                    ) : null}
                  </span>
                </div>
                {(() => {
                  const { topic, text } = splitTopic(post.body);
                  return (
                    <>
                      {topic ? (
                        <span className="mt-3 inline-block rounded-full bg-[var(--accent)]/15 px-2 py-0.5 text-[11px] font-medium text-[var(--accent)]">
                          {topicLabel(topic)}
                        </span>
                      ) : null}
                      <p className="mt-2 whitespace-pre-wrap break-words leading-relaxed text-[var(--fg)]">{text}</p>
                    </>
                  );
                })()}
                {post.trade ? (
                  <div className="mt-3">
                    <TradeCard t={post.trade} />
                  </div>
                ) : null}
                <div className="mt-3 flex items-center gap-4 text-xs text-[var(--fg-muted)]">
                  <button
                    type="button"
                    aria-pressed={!!post.likes?.mine}
                    onClick={() =>
                      act(`/community/posts/${post.post_id}/like`, { method: post.likes?.mine ? "DELETE" : "POST" }, "")
                    }
                    className={cn(
                      "inline-flex h-8 items-center gap-1.5 rounded-full px-2.5 transition-colors hover:bg-[var(--surface-2)]",
                      post.likes?.mine && "text-[var(--accent)]",
                    )}
                  >
                    <ThumbsUp className={cn("size-3.5", post.likes?.mine && "fill-current")} aria-hidden /> Helpful
                    {post.likes?.count ? <span className="tabular-nums">{post.likes.count}</span> : null}
                  </button>
                  <span className="inline-flex items-center gap-1.5">
                    <MessageSquare className="size-3.5" aria-hidden /> {(post.comments ?? []).length}
                  </span>
                </div>

                <div className="mt-3 space-y-2.5 border-t border-[var(--border)] pt-3">
                  {(post.comments ?? []).map((c) => (
                    <div key={c.comment_id} className="flex items-start justify-between gap-2 text-xs">
                      <p className="min-w-0 break-words rounded-lg bg-[var(--surface-2)] px-3 py-2">
                        <span className="font-semibold">{who(c.author_id, c.mine, c.author)}</span>{" "}
                        <span className="text-[var(--fg-subtle)]">{when(c.created_at)}</span>
                        <span className="mt-0.5 block text-[var(--fg)]">{c.body}</span>
                      </p>
                      <span className="flex shrink-0 gap-1 text-[var(--fg-muted)]">
                        {!c.mine ? (
                          <button
                            type="button"
                            aria-label="Report comment"
                            className="grid size-7 place-items-center rounded-md hover:text-[var(--fg)]"
                            onClick={() => setReporting({ type: "comment", id: c.comment_id })}
                          >
                            <Flag className="size-3.5" />
                          </button>
                        ) : null}
                        {c.can_delete ? (
                          <button
                            type="button"
                            aria-label="Delete comment"
                            className="grid size-7 place-items-center rounded-md hover:text-[var(--danger)]"
                            onClick={() => act(`/community/comments/${c.comment_id}`, { method: "DELETE" }, "Comment deleted.")}
                          >
                            <Trash2 className="size-3.5" />
                          </button>
                        ) : null}
                      </span>
                    </div>
                  ))}
                  <form
                    className="flex gap-2"
                    onSubmit={(event) => {
                      event.preventDefault();
                      const text = drafts[post.post_id] ?? "";
                      if (!text.trim()) return;
                      act(`/community/posts/${post.post_id}/comments`, { method: "POST", body: { body: text } }, "Comment added.");
                      setDrafts((d) => ({ ...d, [post.post_id]: "" }));
                    }}
                  >
                    <input
                      value={drafts[post.post_id] ?? ""}
                      onChange={(e) => setDrafts((d) => ({ ...d, [post.post_id]: e.target.value }))}
                      aria-label="Write a comment"
                      placeholder="Write a comment…"
                      maxLength={1000}
                      className="h-9 min-w-0 flex-1 rounded-md border border-[var(--border)] bg-transparent px-3 text-xs focus:border-[var(--accent)] focus:outline-none"
                    />
                    <button
                      type="submit"
                      className="inline-flex h-9 items-center gap-1 rounded-md border border-[var(--border)] px-3 text-xs hover:border-[var(--accent)]"
                    >
                      <MessageSquare className="size-3.5" /> Reply
                    </button>
                  </form>
                </div>
              </li>
            );
          })}
        </ul>
        {shown.length === 0 ? (
          <div className={cn(card, "text-center")}>
            <MessageSquare className="mx-auto size-6 text-[var(--accent)]" aria-hidden />
            <p className="mt-2 text-sm font-medium text-[var(--fg)]">
              {filter === "all" || filter === "post" ? "No member posts yet" : "Nothing here yet"}
            </p>
            <p className="mt-1 text-xs text-[var(--fg-muted)]">Tap Post to ask a question or share a lesson from your trading.</p>
          </div>
        ) : stream && memberCount === 0 && filter === "all" ? (
          <p className="text-center text-xs text-[var(--fg-muted)]">No member posts yet. Be the first to start a conversation.</p>
        ) : null}
        <p className="text-[11px] text-[var(--fg-subtle)]">
          Posts are opinions of members, not financial advice. Report anything that breaks the rules.
        </p>
      </DeskQueryState>
      <ReasonDialog
        open={reporting !== null}
        title={reporting?.type === "comment" ? "Report this comment" : "Report this post"}
        body="Tell the moderators what is wrong, for example spam, a scam, abuse or promises of profit."
        confirmLabel="Send report"
        onCancel={() => setReporting(null)}
        onConfirm={(reason) => {
          if (reporting)
            act(
              "/community/reports",
              { method: "POST", body: { target_type: reporting.type, target_id: reporting.id, reason } },
              "Thanks. A moderator will review it.",
            );
          setReporting(null);
        }}
      />
    </div>
  );
}
