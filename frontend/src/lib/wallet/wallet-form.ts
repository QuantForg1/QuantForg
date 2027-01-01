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

export const STATUS: Record<string, { label: string; tone: "success" | "warning" | "danger" | "neutral" }> = {
  pending: { label: "In review", tone: "warning" },
  completed: { label: "Completed", tone: "success" },
  rejected: { label: "Rejected", tone: "danger" },
  cancelled: { label: "Cancelled", tone: "neutral" },
};
