"use client";

import { useEffect, useMemo, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { Sidebar } from "@/components/layout/sidebar";
import { Topbar } from "@/components/layout/topbar";
import { CommandPalette } from "@/components/layout/command-palette";
import { isCustomerRoute } from "@/lib/navigation/customer-routes";
import { MobileTabBar } from "@/components/layout/mobile-tab-bar";
import { useAuth } from "@/providers/auth-provider";
import { BrandMark } from "@/components/brand/brand-logo";
import { Skeleton } from "@/components/ui/skeleton";
import { OfflineBanner } from "@/components/system/offline-banner";
import { ErrorBoundary } from "@/components/ui/error-boundary";
import { cn } from "@/lib/utils";
import { labelForHref, pushRecentPage } from "@/lib/workspace/nav-memory";
import { visiblePrimaryRail } from "@/components/layout/nav-config";
import { canAccessIteOps } from "@/lib/auth/ite-ops-access";
import { SupportWidget } from "@/components/platform/support-widget";
import { AiAssistantFab } from "@/components/assistant/ai-assistant-fab";
import { AdminShell } from "@/components/admin/admin-shell";
import { isAdminPath } from "@/components/admin/admin-nav-config";
import { getAccessToken } from "@/lib/auth/session";

/** Full-bleed zero-scroll operating surfaces. */
const OS_FULLBLEED_PATHS = [
  "/book",
  "/research",
  "/strategy",
  "/ai-signals",
];

function deskId(pathname: string): string {
  if (
    pathname.startsWith("/portfolio") ||
    pathname.startsWith("/performance") ||
    pathname.startsWith("/exposure") ||
    pathname.startsWith("/allocation") ||
    pathname.startsWith("/book") ||
    pathname.startsWith("/risk-center")
  ) {
    return "book";
  }
  if (pathname.startsWith("/research") || pathname.startsWith("/screeners")) {
    return "research";
  }
  if (pathname.startsWith("/ai-signals") || pathname.startsWith("/counsel")) {
    return "counsel";
  }
  if (pathname.startsWith("/journal") || pathname.startsWith("/trade-replay")) {
    return "journal";
  }
  if (pathname.startsWith("/broker") || pathname.startsWith("/gateway")) {
    return "broker";
  }
  if (pathname.startsWith("/notifications") || pathname.startsWith("/alerts")) {
    return "inbox";
  }
  if (pathname.startsWith("/settings") || pathname.startsWith("/integrations")) {
    return "settings";
  }
  return "app";
}

/** ⌘1–8 map to desks that declare a shortcut on the visible rail. */
function deskShortcutsFor(rail: ReturnType<typeof visiblePrimaryRail>): string[] {
  const slots: string[] = [];
  for (const item of rail) {
    if (!item.shortcut) continue;
    const idx = Number(item.shortcut) - 1;
    if (idx >= 0 && idx <= 7) slots[idx] = item.href;
  }
  return slots;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const { loading, isAuthenticated, refreshMe, user } = useAuth();
  const rail = visiblePrimaryRail(canAccessIteOps(user));
  const deskShortcuts = useMemo(() => deskShortcutsFor(rail), [rail]);
  const router = useRouter();
  const pathname = usePathname();
  const [cmdOpen, setCmdOpen] = useState(false);
  const adminPortal = isAdminPath(pathname);
  const isFullBleed =
    !adminPortal &&
    OS_FULLBLEED_PATHS.some(
      (p) => pathname === p || pathname.startsWith(`${p}/`),
    );
  /** Trading terminal needs the content column; the ops desk below still scrolls. */
  const wideDesk = pathname === "/auto-trading";
  const compactChrome = isFullBleed;

  // Signed out: never show an error screen. While a token is still stored, the
  // session check is retried quietly (slow network); otherwise go to sign in.
  const [silentRetries, setSilentRetries] = useState(0);
  useEffect(() => {
    if (loading || isAuthenticated) {
      if (isAuthenticated && silentRetries !== 0) setSilentRetries(0);
      return;
    }
    const tokenStored = Boolean(getAccessToken());
    if (tokenStored && silentRetries < 4) {
      const t = window.setTimeout(() => {
        setSilentRetries((n) => n + 1);
        void refreshMe();
      }, 1500);
      return () => window.clearTimeout(t);
    }
    const next =
      pathname && pathname !== "/" && !pathname.startsWith("/login")
        ? `?next=${encodeURIComponent(pathname)}`
        : "";
    router.replace(`/login${next}`);
    // Fallback if client navigation stalls (slow mobile data).
    const hard = window.setTimeout(() => {
      if (!window.location.pathname.startsWith("/login")) window.location.replace(`/login${next}`);
    }, 2500);
    return () => window.clearTimeout(hard);
  }, [loading, isAuthenticated, silentRetries, refreshMe, router, pathname]);

  // Customers see the product desks only; operator/legacy pages redirect.
  const customerBlocked =
    !loading &&
    isAuthenticated &&
    !adminPortal &&
    !canAccessIteOps(user) &&
    !isCustomerRoute(pathname || "/");
  // Admin portal: only the designated owner account (server enforces it too).
  const adminDenied = !loading && isAuthenticated && adminPortal && !canAccessIteOps(user);
  useEffect(() => {
    if (adminDenied) router.replace("/dashboard");
  }, [adminDenied, router]);
  useEffect(() => {
    if (customerBlocked) router.replace("/dashboard");
  }, [customerBlocked, router]);

  useEffect(() => {
    if (loading || !isAuthenticated) return;
    try {
      if (window.sessionStorage.getItem("qf_mfa_pending") === "1") {
        router.replace("/mfa");
      }
    } catch {
      /* ignore */
    }
  }, [loading, isAuthenticated, router]);

  useEffect(() => {
    if (!pathname || pathname.startsWith("/login")) return;
    pushRecentPage({ href: pathname, label: labelForHref(pathname) });
  }, [pathname]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!(e.metaKey || e.ctrlKey)) return;
      if (e.key < "1" || e.key > "8") return;
      const idx = Number(e.key) - 1;
      const href = deskShortcuts[idx];
      if (!href) return;
      e.preventDefault();
      router.push(href);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [router, deskShortcuts]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="flex w-full max-w-sm flex-col items-center gap-4 p-6">
          <BrandMark size={48} className="opacity-90" />
          <div className="w-full space-y-3">
            <Skeleton className="mx-auto h-8 w-40" />
            <Skeleton className="h-24 w-full" />
            <Skeleton className="h-24 w-full" />
          </div>
          <span className="sr-only">Authenticating QuantForg</span>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="flex w-full max-w-sm flex-col items-center gap-4 p-6">
          <BrandMark size={48} className="opacity-90" />
          <div className="w-full space-y-3">
            <Skeleton className="mx-auto h-8 w-40" />
            <Skeleton className="h-24 w-full" />
          </div>
          <span className="sr-only">Opening QuantForg</span>
        </div>
      </div>
    );
  }

  if (adminPortal) {
    if (adminDenied) return null;
    return <AdminShell>{children}</AdminShell>;
  }

  if (customerBlocked) {
    return null;
  }

  return (
    <div className={cn("relative flex text-[var(--fg)]", pathname === "/strategy" ? "h-dvh overflow-hidden" : "min-h-screen")}>
      <Sidebar />
      <div className={cn("flex min-w-0 flex-1 flex-col lg:pl-[var(--shell-sidebar-width,3.5rem)]", pathname === "/strategy" ? "h-dvh overflow-hidden" : "min-h-screen")}>
        <OfflineBanner />
        <Topbar onOpenCommand={() => setCmdOpen(true)} compact={compactChrome} />
        <main
          id="main-content"
          data-desk={deskId(pathname)}
          className={cn(
            "flex min-h-0 flex-1 flex-col",
            isFullBleed
              ? // Desks that size themselves never overflow; on phones a taller desk
                // must still scroll instead of being cut off.
                "overflow-x-clip overflow-y-auto p-0"
              : wideDesk
                ? "overflow-x-clip overflow-y-auto px-3 py-3 lg:px-4 lg:py-3"
                : "overflow-x-clip overflow-y-auto px-4 py-4 sm:p-6 lg:p-8",
            pathname === "/strategy"
              ? "pb-0"
              : "pb-[calc(var(--shell-mobile-content-pad-bottom)+1rem)] lg:pb-8",
          )}
          tabIndex={-1}
        >
          <ErrorBoundary>
            <div
              key={pathname}
              className={cn(
                isFullBleed
                  ? cn(
                      "min-h-0 w-full max-w-none flex-1 qf-motion-desk",
                      pathname === "/strategy" && "flex h-full flex-col",
                    )
                  : wideDesk
                    ? "mx-auto w-full max-w-none qf-motion-desk"
                    : "mx-auto w-full max-w-[1600px] qf-motion-desk",
              )}
            >
              {children}
            </div>
          </ErrorBoundary>
        </main>
      </div>
      <MobileTabBar />
      <CommandPalette open={cmdOpen} onOpenChange={setCmdOpen} />
      {pathname === "/support" || pathname.startsWith("/support/") ? (
        <SupportWidget />
      ) : null}
      <AiAssistantFab />
    </div>
  );
}
