export type WalletKind = "deposit" | "withdrawal";

export function money(value: unknown, currency = "USD"): string {
  const n = Number(value);
  if (value == null || value === "" || !Number.isFinite(n)) return "—";
  return new Intl.NumberFormat("en-US", { style: "currency", currency }).format(n);
}

/** Empty when the amount can be sent. The server checks it again. */
export function amountProblem(input: {
  kind: WalletKind;
  amount: string;
  min: number;
  max: number;
  available: number;
}): string {
  const text = input.amount.trim();
  if (!text) return "Enter an amount.";
  if (!/^\d+(\.\d{1,2})?$/.test(text)) return "Use numbers only, with up to two decimals.";
  const n = Number(text);
  if (n < input.min) return `The minimum is ${money(input.min)}.`;
  if (n > input.max) return `The maximum is ${money(input.max)}.`;
  if (input.kind === "withdrawal" && n > input.available)
    return `You can withdraw up to ${money(input.available)}.`;
  return "";
}

type Tone = "success" | "warning" | "danger" | "neutral";

export const STATUS: Record<string, { label: string; tone: Tone }> = {
  waiting: { label: "Awaiting payment", tone: "warning" },
  review: { label: "In review", tone: "warning" },
  pending: { label: "In review", tone: "warning" },
  processing: { label: "Sending", tone: "warning" },
  completed: { label: "Completed", tone: "success" },
  rejected: { label: "Rejected", tone: "danger" },
  cancelled: { label: "Cancelled", tone: "neutral" },
  expired: { label: "Expired", tone: "neutral" },
  failed: { label: "Not completed", tone: "danger" },
};

/** 0 waiting for the transfer, 1 seen on the network, 2 added to the balance. */
export function depositStep(status: string, provider: string): 0 | 1 | 2 {
  if (status === "completed") return 2;
  return ["confirming", "confirmed", "sending", "finished"].includes(provider) ? 1 : 0;
}

/** "0xdAC1…1ec7": enough to compare, short enough for a phone. */
export function shortAddress(value: string): string {
  return value.length > 16 ? `${value.slice(0, 8)}…${value.slice(-6)}` : value;
}
