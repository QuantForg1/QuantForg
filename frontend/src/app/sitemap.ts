import type { MetadataRoute } from "next";
import { LEARN_PAGES, learnPath } from "@/lib/marketing/learn-catalog";
import { fetchCourse, fetchCourses, soft } from "@/lib/courses/server";
import { lessonRef } from "@/lib/courses/types";
import { STRATEGIES } from "@/lib/seo/strategy-content";

export const revalidate = 3600;

const SITE =
  process.env.NEXT_PUBLIC_APP_URL?.replace(/\/$/, "") || "https://www.quantforg.com";

/**
 * Public, indexable routes only — never include authenticated desks.
 *
 * lastModified is omitted on purpose. Emitting `new Date()` made every crawl
 * look like a content change. Set lastModified only when a page’s content
 * actually changes.
 */
export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const courseUrls = await courseEntries();
  const core: Array<[string, number, "daily" | "weekly" | "monthly"]> = [
    ["/", 1, "weekly"],
    ["/gold-trading-robot", 0.95, "weekly"],
    ["/mt5-expert-advisor", 0.85, "weekly"],
    ["/ai-trading-assistant", 0.9, "weekly"],
    ["/strategies", 0.9, "weekly"],
    ["/learn", 0.8, "monthly"],
    ["/pricing", 0.9, "weekly"],
    ["/live", 0.7, "daily"],
    ["/track-record", 0.8, "daily"],
    ["/status", 0.4, "daily"],
    ["/tools", 0.9, "weekly"],
    ["/competition", 0.8, "daily"],
    ["/affiliates", 0.6, "monthly"],
    ["/tools/lot-size", 0.85, "monthly"],
    ["/tools/market-replay", 0.8, "monthly"],
    ["/weekly-outlook", 0.8, "weekly"],
    ["/tools/pip-value", 0.8, "monthly"],
    ["/tools/margin", 0.8, "monthly"],
    ["/tools/profit-loss", 0.75, "monthly"],
    ["/tools/risk-of-ruin", 0.75, "monthly"],
    ["/tools/prop-firm", 0.8, "monthly"],
    ["/tools/sessions", 0.8, "daily"],
    ["/tools/economic-calendar", 0.85, "daily"],
    ["/tools/trading-plan", 0.7, "monthly"],
    ["/tools/broker-check", 0.8, "monthly"],
    ["/courses", 0.8, "weekly"],
    ["/gold-signals", 0.8, "daily"],
    ["/register", 0.7, "monthly"],
    ["/contact", 0.5, "monthly"],
    ["/login", 0.4, "monthly"],
    ["/privacy", 0.3, "monthly"],
    ["/terms", 0.3, "monthly"],
    ["/risk-disclosure", 0.3, "monthly"],
  ];
  return [
    ...core.map(([path, priority, changeFrequency]) => ({
      url: `${SITE}${path === "/" ? "" : path}`,
      changeFrequency,
      priority,
    })),
    ...LEARN_PAGES.map((page) => ({
      url: `${SITE}${learnPath(page.slug)}`,
      changeFrequency: "monthly" as const,
      priority: 0.7,
    })),
    ...courseUrls,
    ...STRATEGIES.map((s) => ({
      url: `${SITE}/strategies/${s.slug}`,
      changeFrequency: "monthly" as const,
      priority: 0.7,
    })),
  ];
}

async function courseEntries(): Promise<MetadataRoute.Sitemap> {
  const courses = (await soft(() => fetchCourses())) ?? [];
  const out: MetadataRoute.Sitemap = [];
  // Sequential on purpose: a burst of parallel reads can trip the API's DB pool.
  for (const c of courses) {
    const base = `${SITE}/courses/${c.slug}`;
    out.push({ url: base, changeFrequency: "monthly", priority: 0.8 });
    const d = await soft(() => fetchCourse(c.slug));
    if (!d) continue;
    for (const l of d.lessons) {
      if (l.kind === "exam") continue;
      out.push({ url: `${base}/learn/${lessonRef(l)}`, changeFrequency: "monthly", priority: 0.6 });
    }
  }
  return out;
}
