import type { LucideIcon } from "lucide-react";
import {
  IdCard,
  Filter,
  Activity,
  Bell,
  Building2,
  Copy,
  CreditCard,
  FileSearch,
  GraduationCap,
  Headphones,
  KeyRound,
  Layers,
  LayoutDashboard,
  LineChart,
  Mail,
  Radio,
  Receipt,
  ScrollText,
  Settings2,
  Shield,
  SlidersHorizontal,
  TrendingUp,
  Trophy,
  UserCog,
  Users,
  Wallet,
} from "lucide-react";

export const ADMIN_SIDEBAR_WIDTH = "16.5rem";

/** True when the app should render the enterprise Admin Portal shell (not trader rail). */
export function isAdminPath(pathname: string | null | undefined): boolean {
  if (!pathname) return false;
  return pathname === "/admin" || pathname.startsWith("/admin/");
}

export type AdminNavItem = {
  label: string;
  href: string;
  hint?: string;
  icon: LucideIcon;
};

export type AdminNavGroup = {
  title: string;
  items: AdminNavItem[];
};

/**
 * Canonical Admin Portal navigation.
 * Deep links into existing COP / ops routes — no parallel business logic.
 */
export const ADMIN_NAV_GROUPS: AdminNavGroup[] = [
  {
    title: "Overview",
    items: [
      {
        label: "Dashboard",
        href: "/admin",
        hint: "Platform KPIs, health, recent admin activity",
        icon: LayoutDashboard,
      },
      {
        label: "Growth",
        href: "/admin/growth",
        hint: "Sign-ups, activation and revenue trends",
        icon: LineChart,
      },
    ],
  },
  {
    title: "Customers",
    items: [
      {
        label: "Users",
        href: "/admin/users",
        hint: "Search customers, subscriptions, brokers and access",
        icon: Users,
      },
      {
        label: "Identity checks",
        href: "/admin/verifications",
        hint: "Who is verified, and who needs a decision",
        icon: IdCard,
      },
      {
        label: "Activation funnel",
        href: "/admin/growth-funnel",
        hint: "Sign-ups, first steps, demo trials, paying customers",
        icon: Filter,
      },
      {
        label: "Customer operations",
        href: "/admin/customer-ops",
        hint: "Fleet, workspace, licenses, brokers",
        icon: UserCog,
      },
      {
        label: "Support desk",
        href: "/admin/support",
        hint: "Tickets, AI history, human handoff",
        icon: Headphones,
      },
    ],
  },
  {
    title: "Revenue",
    items: [
      {
        label: "Orders",
        href: "/admin/orders",
        hint: "Every order, who placed it, void or cancel",
        icon: Receipt,
      },
      {
        label: "Broker wallet",
        href: "/admin/broker-wallet",
        hint: "Client balances, withdrawals to pay, deposits to review",
        icon: Wallet,
      },
      {
        label: "Plans & pricing",
        href: "/admin/plans",
        hint: "Catalog pricing, revenue KPIs, manual license grant",
        icon: CreditCard,
      },
      {
        label: "Licenses",
        href: "/admin/customer-ops#licenses",
        hint: "Assignment, expiry, renewal status",
        icon: KeyRound,
      },
      {
        label: "Affiliates & competitions",
        href: "/admin/partners",
        hint: "Affiliate payouts and competition winners",
        icon: Trophy,
      },
    ],
  },
  {
    title: "Trading",
    items: [
      {
        label: "Owner control",
        href: "/admin/control",
        hint: "Policy, risk gates, live authorization panel",
        icon: SlidersHorizontal,
      },
      {
        label: "Live trading",
        href: "/admin/live-trading",
        hint: "DISABLED · ARM · ENABLE · KILL (safeguards intact)",
        icon: Radio,
      },
      {
        label: "Copy trading",
        href: "/admin/copy-trading",
        hint: "Demo · real-money switch · test signal",
        icon: Copy,
      },
      {
        label: "Connected brokers",
        href: "/admin/brokers",
        hint: "Ownership, health, sync (credentials redacted)",
        icon: Building2,
      },
      {
        label: "Multi-account ops",
        href: "/admin/multi-account",
        hint: "Dispatch queue · workers · observe only",
        icon: Layers,
      },
      {
        label: "Live trading evidence",
        href: "/admin/live-trading-evidence",
        hint: "Evidence program, observe only",
        icon: FileSearch,
      },
    ],
  },
  {
    title: "Content & messages",
    items: [
      {
        label: "Course Studio",
        href: "/admin/courses",
        hint: "Write and publish Academy courses",
        icon: GraduationCap,
      },
      {
        label: "Emails",
        href: "/admin/emails",
        hint: "Every email template, previews, test sends, delivery log",
        icon: Mail,
      },
      {
        label: "In-app notifications",
        href: "/admin/customer-ops#notifications",
        hint: "User and administrative alerts",
        icon: Bell,
      },
    ],
  },
  {
    title: "Operations",
    items: [
      {
        label: "NOC / workers",
        href: "/admin/noc",
        hint: "Observe-only operations command",
        icon: Activity,
      },
      {
        label: "Reliability",
        href: "/admin/reliability",
        hint: "Safety gates and readiness",
        icon: Shield,
      },
      {
        label: "Continuous improvement",
        href: "/admin/continuous-improvement",
        hint: "CIP desk, observe only",
        icon: TrendingUp,
      },
      {
        label: "Enterprise settings",
        href: "/admin/enterprise",
        hint: "SaaS controls, access, compliance",
        icon: Settings2,
      },
      {
        label: "Audit log",
        href: "/admin/customer-ops#audit",
        hint: "Administrative action history",
        icon: ScrollText,
      },
    ],
  },
];

export function adminNavActive(
  pathname: string,
  hash: string,
  href: string,
): boolean {
  const normalizedHash = hash.replace(/^#/, "");
  const [path, frag] = href.split("#");

  if (frag) {
    const pathMatch =
      pathname === path ||
      (path !== "/admin" && pathname.startsWith(`${path}/`));
    return pathMatch && normalizedHash === frag;
  }

  if (path === "/admin") {
    return pathname === "/admin";
  }

  return pathname === path || pathname.startsWith(`${path}/`);
}
