"use client";

import * as React from "react";

import { cn } from "@/lib/utils";

export type SwitchProps = Omit<
  React.ButtonHTMLAttributes<HTMLButtonElement>,
  "onChange" | "role" | "aria-checked" | "type"
> & {
  checked: boolean;
  onCheckedChange: (next: boolean) => void;
  /** Colour of the "on" track. Defaults to the brand accent. */
  tone?: "accent" | "success";
};

/**
 * One switch for the whole app: a 44×24 track with a 20px thumb.
 * The visible control stays compact while an invisible ::after layer
 * gives a 44px touch target, so the global mobile `min-height: 44px`
 * rule never stretches it (see globals.css, `[role="switch"]`).
 */
export const Switch = React.forwardRef<HTMLButtonElement, SwitchProps>(function Switch(
  { checked, onCheckedChange, tone = "accent", className, disabled, onClick, ...rest },
  ref,
) {
  return (
    <button
      ref={ref}
      type="button"
      role="switch"
      aria-checked={checked}
      data-compact
      data-state={checked ? "on" : "off"}
      disabled={disabled}
      onClick={(e) => {
        onClick?.(e);
        if (!e.defaultPrevented) onCheckedChange(!checked);
      }}
      className={cn(
        "qf-switch relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full border p-0",
        "transition-[background-color,border-color,box-shadow] duration-[var(--duration-fast)] ease-out",
        "after:absolute after:-inset-x-1 after:-inset-y-2.5 after:content-['']",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--bg)]",
        "disabled:cursor-not-allowed disabled:opacity-45",
        checked
          ? tone === "success"
            ? "border-transparent bg-[var(--success)]"
            : "border-transparent bg-[var(--accent)] shadow-[0_0_0_3px_color-mix(in_srgb,var(--accent)_18%,transparent)]"
          : "border-[var(--border-strong,var(--border))] bg-[var(--surface-3)]",
        className,
      )}
      {...rest}
    >
      <span
        aria-hidden
        className={cn(
          "pointer-events-none block h-5 w-5 rounded-full bg-white shadow-[0_1px_3px_rgba(0,0,0,0.35)]",
          "transition-transform duration-[var(--duration-fast)] ease-out",
          checked ? "translate-x-[1.25rem]" : "translate-x-[0.125rem]",
        )}
      />
    </button>
  );
});
