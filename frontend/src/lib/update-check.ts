/**
 * A page left open on a phone keeps running the version it was opened with, so
 * customers still saw old texts and old bugs after a fix was live.
 */
export function shouldReload(input: {
  running: string;
  live: string;
  alreadyReloadedFor: string | null;
  /** Something is typed in a field on this page. */
  editing: boolean;
}): boolean {
  if (!input.running || !input.live || input.running === input.live) return false;
  // One reload per version: a cached page must never cause a loop.
  if (input.alreadyReloadedFor === input.live) return false;
  return !input.editing;
}
