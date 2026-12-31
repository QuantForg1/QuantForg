/** What a VPS terminal is doing, in words an owner can act on. */

export type WorkerSlotStatus = {
  label: string;
  tone: "success" | "warning" | "danger" | "neutral";
  assigned: boolean;
  detail: string;
};

const text = (v: unknown) => String(v ?? "").trim();

/** Terminals report about every 30 s; a slow login can stretch that. */
const OFFLINE_AFTER_MS = 5 * 60_000;

export function workerSlotStatus(
  row: Record<string, unknown>,
  now: number = Date.now(),
): WorkerSlotStatus {
  const assigned = text(row.customer_server) !== "";
  const beat = Date.parse(text(row.last_heartbeat_at));
  if (!Number.isFinite(beat) || now - beat > OFFLINE_AFTER_MS) {
    return {
      label: "Offline",
      tone: "danger",
      assigned,
      detail: "The VPS has not reported for more than 5 minutes.",
    };
  }
  if (!assigned) return { label: "Free", tone: "neutral", assigned, detail: "" };
  if (text(row.lifecycle).toLowerCase() === "ready") {
    if (row.trade_allowed === false) {
      return {
        label: "Verified",
        tone: "warning",
        assigned,
        detail: "The broker does not allow trading on this account.",
      };
    }
    return text(row.robot_state) === "RUNNING"
      ? { label: "Verified · robot on", tone: "success", assigned, detail: "" }
      : {
          label: "Verified",
          tone: "success",
          assigned,
          detail: "The customer has not started the robot.",
        };
  }
  const error = text(row.last_error);
  return {
    label: "Logging in",
    tone: "warning",
    assigned,
    detail:
      error === "terminal_no_answer"
        ? "MT5 has not reached the broker yet. It tries again by itself."
        : error,
  };
}
