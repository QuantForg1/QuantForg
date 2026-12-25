"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { platformApi } from "@/lib/api/endpoints";
import { getRuntimeApiBaseUrl } from "@/lib/env";
import { cn } from "@/lib/utils";
import { useAuth } from "@/providers/auth-provider";

export type ProfileLite = { avatar_url?: string | null; full_name?: string | null; username?: string | null };

/** One source of truth for the signed-in user's name and photo. */
export function useMyProfile() {
  const { user, isAuthenticated } = useAuth();
  const q = useQuery({
    queryKey: ["profile"],
    queryFn: platformApi.profile,
    retry: false,
    staleTime: 5 * 60_000,
    enabled: isAuthenticated,
  });
  const p = (q.data ?? {}) as ProfileLite;
  const name = (p.full_name || user?.display_name || user?.email?.split("@")[0] || "").trim();
  return { name, avatarUrl: avatarSrc(p.avatar_url), email: user?.email ?? "", query: q };
}

/** Turns the stored path (/api/v1/profile/avatar/...) into a URL this browser can load. */
export function avatarSrc(url: string | null | undefined): string | null {
  if (!url) return null;
  if (url.startsWith("supabase://")) return null; // old uploads that were never stored
  if (/^https?:\/\//.test(url) || url.startsWith("data:") || url.startsWith("blob:")) return url;
  if (url.startsWith("/api/v1/")) return `${getRuntimeApiBaseUrl()}${url.slice("/api/v1".length)}`;
  return url;
}

export function initialsOf(name: string): string {
  const parts = name
    .replace(/[^\p{L}\p{N}\s]/gu, " ")
    .split(/\s+/)
    .filter(Boolean);
  if (parts.length === 0) return "QF";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
}

/** Deterministic, calm gradient per name so initials avatars are distinguishable. */
function gradientFor(name: string): string {
  let h = 0;
  for (const ch of name) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  const hues = [186, 200, 214, 168, 228, 152];
  const a = hues[h % hues.length];
  return `linear-gradient(135deg, hsl(${a} 85% 52%), hsl(${(a + 28) % 360} 80% 38%))`;
}

export function UserAvatar({
  name,
  src,
  size = 32,
  className,
  ring = false,
}: {
  name: string;
  src?: string | null;
  size?: number;
  className?: string;
  ring?: boolean;
}) {
  const [failed, setFailed] = useState<string | null>(null);
  src = avatarSrc(src);
  const showImg = Boolean(src) && failed !== src;
  return (
    <span
      className={cn(
        "relative inline-flex shrink-0 select-none items-center justify-center overflow-hidden rounded-full font-semibold text-white",
        ring && "ring-2 ring-[var(--bg)] outline outline-1 outline-[color-mix(in_srgb,var(--accent)_45%,transparent)]",
        className,
      )}
      style={{ width: size, height: size, fontSize: Math.max(10, Math.round(size * 0.38)), background: showImg ? "var(--surface-2)" : gradientFor(name || "QF") }}
      aria-hidden
    >
      {showImg ? (
        // eslint-disable-next-line @next/next/no-img-element
        <img src={src!} alt="" className="h-full w-full object-cover" onError={() => setFailed(src ?? null)} draggable={false} />
      ) : (
        <span className="tracking-wide">{initialsOf(name)}</span>
      )}
    </span>
  );
}

export function MyAvatar({ size = 32, className, ring }: { size?: number; className?: string; ring?: boolean }) {
  const { name, avatarUrl } = useMyProfile();
  return <UserAvatar name={name} src={avatarUrl} size={size} className={className} ring={ring} />;
}
