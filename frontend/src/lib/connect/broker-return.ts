/** Pages that send people to the Broker page to connect, and back again. */
export const BROKER_RETURN = {
  journal: { href: "/my-journal", label: "My trading journal" },
  discipline: { href: "/discipline", label: "Discipline" },
  competition: { href: "/competitions", label: "Demo competition" },
  prop: { href: "/prop-companion", label: "Prop firm companion" },
  profile: { href: "/public-profile", label: "Public profile" },
} as const;

export type BrokerReturnKey = keyof typeof BROKER_RETURN;

/** Only known keys are followed, never an address from the link itself. */
export function brokerReturn(from: string | null | undefined) {
  return from && Object.hasOwn(BROKER_RETURN, from) ? BROKER_RETURN[from as BrokerReturnKey] : null;
}

export function connectHref(from: BrokerReturnKey): string {
  return `/broker?from=${from}`;
}
