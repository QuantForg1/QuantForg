/**
 * Accounts & wallet and identity verification are hidden for now (owner's
 * choice, 2 Jan 2027). Nothing was removed: set this to false to bring back the
 * menu entry and the customer pages. Owner and admin can still open them by URL.
 */
export const WALLET_HIDDEN: boolean = true;

export function isHiddenRoute(href: string): boolean {
  return WALLET_HIDDEN && ["/funds", "/verification"].includes(href);
}

/**
 * Routes an ordinary customer may open inside the authenticated app.
 *
 * The app holds ~300 pages; most are owner/operator desks, research labs and
 * legacy acceptance pages. Customers reach only the product desks below; any
 * other in-app URL redirects to Overview. Owner/admin keep every page. This is
 * a UX boundary: privileged APIs are still enforced on the server.
 */
const ALL_CUSTOMER_ROUTES: readonly string[] = [
  // Rail desks
  "/dashboard",
  "/intelligence",
  "/ai-assistant",
  "/signals",
  "/book",
  "/broker",
  "/research",
  "/strategy",
  "/marketplace",
  "/robot-control-center",
  "/settings",
  // Linked from those desks / command palette
  "/positions",
  "/orders",
  "/portfolio",
  "/markets",
  "/symbols",
  "/journal",
  "/trading-journal",
  "/counsel",
  "/notifications",
  "/support",
  "/profile",
  "/get-started",
  "/whats-new",
  "/shortcuts",
  "/wallet",
  "/funds",
  "/verification",
  "/ai-trading-intelligence",
  "/decision-evidence",
  "/ai-robot",
  "/trade-replay",
  "/analytics",
  "/trust",
  "/account-intelligence",
  "/referrals",
  "/community",
  "/my-journal",
  "/copy-trading",
  "/prop-companion",
  "/competitions",
  "/calculators",
  "/discipline",
  "/academy",
  "/invite",
  "/public-profile",
  "/affiliate",
  "/economic-calendar",
];

export const CUSTOMER_ROUTES = ALL_CUSTOMER_ROUTES.filter((route) => !isHiddenRoute(route));

export function isCustomerRoute(pathname: string): boolean {
  const path = (pathname.split("?")[0] || "/").replace(/\/$/, "") || "/";
  return CUSTOMER_ROUTES.some(
    (route) => path === route || path.startsWith(`${route}/`),
  );
}

export function isPrivilegedRole(role: string | null | undefined): boolean {
  const r = String(role ?? "").trim().toLowerCase();
  return r === "owner" || r === "admin";
}
