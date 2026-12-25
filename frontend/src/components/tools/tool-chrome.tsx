"use client";

import { createContext, useContext } from "react";

/** "public": marketing page at /tools. "app": inside the signed-in app at /calculators. */
export type ToolChrome = "public" | "app";

const Ctx = createContext<ToolChrome>("public");

export function ToolChromeProvider({ value, children }: { value: ToolChrome; children: React.ReactNode }) {
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useToolChrome(): ToolChrome {
  return useContext(Ctx);
}

export function toolHref(chrome: ToolChrome, slug?: string): string {
  const base = chrome === "app" ? "/calculators" : "/tools";
  return slug ? `${base}/${slug}` : base;
}
