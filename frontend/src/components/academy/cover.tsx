import { COVER_PHOTOS } from "@/lib/academy/covers";
import { avatarSrc } from "@/components/profile/user-avatar";
import { cn } from "@/lib/utils";

export const THEMES: Record<string, { from: string; to: string; line: string }> = {
  teal: { from: "#063a4a", to: "#0b1f3a", line: "#22d3ee" },
  blue: { from: "#0b2a5b", to: "#0a1630", line: "#60a5fa" },
  emerald: { from: "#063b2f", to: "#0a1a24", line: "#34d399" },
  violet: { from: "#2a1458", to: "#0d1230", line: "#a78bfa" },
  amber: { from: "#3d2a07", to: "#12151f", line: "#fbbf24" },
  sky: { from: "#0a3350", to: "#0b1426", line: "#38bdf8" },
  rose: { from: "#47122a", to: "#131226", line: "#fb7185" },
  indigo: { from: "#1e1b5c", to: "#0b1028", line: "#818cf8" },
  orange: { from: "#4a2208", to: "#141322", line: "#fb923c" },
  cyan: { from: "#08404a", to: "#0b1626", line: "#67e8f9" },
  gold: { from: "#4a3608", to: "#15130d", line: "#facc15" },
  slate: { from: "#1f2a3a", to: "#0b111c", line: "#94a3b8" },
  lime: { from: "#2c3f07", to: "#111a12", line: "#a3e635" },
};

/** Deterministic pseudo-random walk so each course gets its own chart motif. */
function series(seed: string, n = 28): number[] {
  let h = 2166136261;
  for (const ch of seed) h = Math.imul(h ^ ch.charCodeAt(0), 16777619);
  const out: number[] = [];
  let v = 50;
  for (let i = 0; i < n; i++) {
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    v += ((h >>> 0) % 1000) / 1000 * 14 - 6.2;
    v = Math.max(12, Math.min(88, v));
    out.push(v);
  }
  return out;
}

/**
 * Course cover. Uses the owner's uploaded photo when there is one; otherwise an
 * original generated artwork in the course's theme colour.
 */
export function CourseCover({
  slug,
  title,
  theme = "teal",
  photo,
  className,
  label,
}: {
  slug: string;
  title: string;
  theme?: string;
  photo?: string | null;
  className?: string;
  label?: string;
}) {
  const t = THEMES[theme] ?? THEMES.teal;
  photo = photo || COVER_PHOTOS[slug];
  if (photo) {
    return (
      <div className={cn("relative overflow-hidden bg-[var(--surface-2)]", className)}>
        {/* eslint-disable-next-line @next/next/no-img-element -- uploaded or CDN-hosted cover */}
        <img src={avatarSrc(photo) ?? photo} alt="" className="absolute inset-0 size-full object-cover" />
        <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-black/10 to-transparent" />
        {label ? <span className="absolute bottom-3 left-3 text-[11px] font-semibold uppercase tracking-[0.14em] text-white/90">{label}</span> : null}
      </div>
    );
  }
  const pts = series(slug);
  const step = 400 / (pts.length - 1);
  const line = pts.map((v, i) => `${i === 0 ? "M" : "L"}${(i * step).toFixed(1)},${(225 - v * 2.1).toFixed(1)}`).join(" ");
  const id = `g-${slug}`;
  return (
    <div className={cn("relative overflow-hidden", className)} aria-hidden>
      <svg viewBox="0 0 400 225" preserveAspectRatio="xMidYMid slice" className="absolute inset-0 size-full">
        <defs>
          <linearGradient id={`${id}-bg`} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor={t.from} />
            <stop offset="1" stopColor={t.to} />
          </linearGradient>
          <linearGradient id={`${id}-fill`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor={t.line} stopOpacity="0.35" />
            <stop offset="1" stopColor={t.line} stopOpacity="0" />
          </linearGradient>
          <radialGradient id={`${id}-glow`} cx="0.85" cy="0.1" r="0.7">
            <stop offset="0" stopColor={t.line} stopOpacity="0.28" />
            <stop offset="1" stopColor={t.line} stopOpacity="0" />
          </radialGradient>
        </defs>
        <rect width="400" height="225" fill={`url(#${id}-bg)`} />
        <rect width="400" height="225" fill={`url(#${id}-glow)`} />
        {[45, 90, 135, 180].map((y) => (
          <line key={y} x1="0" x2="400" y1={y} y2={y} stroke="#ffffff" strokeOpacity="0.06" />
        ))}
        {[80, 160, 240, 320].map((x) => (
          <line key={x} y1="0" y2="225" x1={x} x2={x} stroke="#ffffff" strokeOpacity="0.04" />
        ))}
        <path d={`${line} L400,225 L0,225 Z`} fill={`url(#${id}-fill)`} />
        <path d={line} fill="none" stroke={t.line} strokeWidth="2.2" strokeLinejoin="round" />
        {pts.map((v, i) =>
          i % 3 === 1 ? (
            <g key={i} opacity="0.55">
              <line x1={i * step} x2={i * step} y1={225 - v * 2.1 - 12} y2={225 - v * 2.1 + 12} stroke={t.line} strokeWidth="1" />
              <rect x={i * step - 3} y={225 - v * 2.1 - 6} width="6" height="12" fill={i % 2 ? t.line : "transparent"} stroke={t.line} strokeWidth="1" rx="1" />
            </g>
          ) : null,
        )}
      </svg>
      <div className="absolute inset-0 flex flex-col justify-end p-4">
        {label ? <span className="text-[10px] font-semibold uppercase tracking-[0.16em]" style={{ color: t.line }}>{label}</span> : null}
        <span className="mt-1 line-clamp-2 text-lg font-semibold leading-tight text-white drop-shadow">{title}</span>
      </div>
    </div>
  );
}
