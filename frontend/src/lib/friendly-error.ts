/**
 * Turn engineering-style load errors into calm, customer-facing text.
 * "Strategy Lab could not be loaded." -> "Reconnecting to Strategy Lab…"
 */
export function friendlyLoadMessage(message: string): string {
  const text = (message || "").trim();
  const m = /^(.+?)\s+(?:could not|couldn't|failed to)\s+(?:be\s+)?(?:load|loaded|fetch|fetched|read)\b/i.exec(text);
  if (m) return `Reconnecting to ${m[1].replace(/^the\s+/i, "")}…`;
  if (/^unable to load/i.test(text) || /^failed to load/i.test(text)) return "Reconnecting…";
  return text;
}

const BARE_HTTP_TEXT = new Set([
  "not found",
  "internal server error",
  "bad gateway",
  "service unavailable",
  "gateway timeout",
  "bad request",
  "unauthorized",
  "forbidden",
  "request failed",
  "method not allowed",
  "unprocessable entity",
  "too many requests",
]);

const INTERNAL_WORDS = /\b(gateway|worker|traceback|exception|sql|postgres|railway|stack|errno|null pointer|keyerror|typeerror)\b/i;

/**
 * True for text that should not reach a customer as-is: raw HTTP reason
 * phrases ("Not Found") and messages that leak internals ("gateway", "SQL").
 */
export function isBareHttpText(text: string): boolean {
  const t = text.trim();
  return BARE_HTTP_TEXT.has(t.toLowerCase()) || INTERNAL_WORDS.test(t) || t.length > 240;
}

/** Plain-language message for an HTTP status (no codes, no internals). */
export function friendlyHttpMessage(status: number): string {
  if (status === 401) return "Your session has ended. Please sign in again.";
  if (status === 403) return "Your account does not have access to this.";
  if (status === 404) return "This information is not available yet.";
  if (status === 408 || status === 504) return "This is taking longer than usual. Please try again.";
  if (status === 409) return "This changed in the meantime. Refresh and try again.";
  if (status === 422 || status === 400) return "Some details are not valid. Please check and try again.";
  if (status === 429) return "Too many requests. Please wait a moment and try again.";
  if (status === 502 || status === 503) return "The service is temporarily unavailable. Please try again shortly.";
  if (status >= 500) return "Something went wrong on our side. Please try again.";
  return "The request could not be completed. Please try again.";
}
