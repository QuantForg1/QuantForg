/** Remember where a new user came from (e.g. a lesson) so sign-up returns them there. */
const KEY = "qf_after_auth";

function safe(path: string | null | undefined): string | null {
  return path && path.startsWith("/") && !path.startsWith("//") ? path : null;
}

export function rememberNextFromUrl(): void {
  try {
    const next = safe(new URLSearchParams(window.location.search).get("next"));
    if (next) window.sessionStorage.setItem(KEY, next);
  } catch {
    /* storage unavailable */
  }
}

export function takeNext(fallback = "/dashboard"): string {
  try {
    const next = safe(window.sessionStorage.getItem(KEY));
    window.sessionStorage.removeItem(KEY);
    return next ?? fallback;
  } catch {
    return fallback;
  }
}
