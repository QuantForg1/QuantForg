"use client";

import * as React from "react";
import * as DialogPrimitive from "@radix-ui/react-dialog";
import { X } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";

export const Dialog = DialogPrimitive.Root;
export const DialogTrigger = DialogPrimitive.Trigger;
export const DialogClose = DialogPrimitive.Close;

export function DialogContent({
  className,
  children,
  ...props
}: React.ComponentPropsWithoutRef<typeof DialogPrimitive.Content>) {
  return (
    <DialogPrimitive.Portal>
      <DialogPrimitive.Overlay className="qf-dialog-overlay fixed inset-0 z-[70] qf-motion-overlay" />
      <DialogPrimitive.Content
        className={cn(
          // Phones: a bottom sheet that fills the width. Larger screens: centred.
          "qf-dialog-panel fixed inset-x-0 bottom-0 z-[70] max-h-[92dvh] w-full overflow-y-auto overscroll-contain rounded-t-2xl border-t border-[var(--border-strong)] px-4 pb-[max(1.25rem,env(safe-area-inset-bottom))] pt-5 shadow-[var(--shadow-elevated)] qf-motion-pop focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)]",
          "sm:inset-x-auto sm:bottom-auto sm:left-1/2 sm:top-1/2 sm:max-h-[min(90dvh,920px)] sm:w-[min(96vw,1100px)] sm:-translate-x-1/2 sm:-translate-y-1/2 sm:rounded-[var(--radius-os)] sm:border sm:p-[var(--space-5)]",
          className,
        )}
        {...props}
      >
        <span aria-hidden className="mx-auto -mt-2 mb-3 block h-1 w-10 rounded-full bg-[var(--border-strong)] sm:hidden" />
        {children}
        <DialogPrimitive.Close asChild>
          <Button
            variant="ghost"
            size="icon"
            className="absolute right-2 top-2 h-10 w-10"
            aria-label="Close dialog"
          >
            <X className="h-4 w-4" />
          </Button>
        </DialogPrimitive.Close>
      </DialogPrimitive.Content>
    </DialogPrimitive.Portal>
  );
}

export function SheetContent({
  className,
  children,
  ...props
}: React.ComponentPropsWithoutRef<typeof DialogPrimitive.Content>) {
  return (
    <DialogPrimitive.Portal>
      <DialogPrimitive.Overlay className="qf-dialog-overlay fixed inset-0 z-[70] qf-motion-overlay" />
      <DialogPrimitive.Content
        className={cn(
          "qf-dialog-panel fixed inset-y-0 right-0 z-[70] flex h-full w-[min(100vw,32rem)] flex-col overflow-y-auto overscroll-contain border-l border-[var(--border)] p-[var(--space-5)] shadow-[var(--shadow-elevated)] qf-motion-sheet focus:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)]",
          className,
        )}
        {...props}
      >
        {children}
        <DialogPrimitive.Close asChild>
          <Button
            variant="ghost"
            size="icon"
            className="absolute right-2 top-2 h-9 w-9"
            aria-label="Close drawer"
          >
            <X className="h-4 w-4" />
          </Button>
        </DialogPrimitive.Close>
      </DialogPrimitive.Content>
    </DialogPrimitive.Portal>
  );
}

export function DialogDescription({
  className,
  ...props
}: React.ComponentPropsWithoutRef<typeof DialogPrimitive.Description>) {
  return (
    <DialogPrimitive.Description
      className={cn("mt-1.5 text-sm leading-relaxed text-[var(--fg-muted)]", className)}
      {...props}
    />
  );
}

export function DialogTitle({
  className,
  ...props
}: React.ComponentPropsWithoutRef<typeof DialogPrimitive.Title>) {
  return (
    <DialogPrimitive.Title
      className={cn(
        "pr-10 text-[var(--text-heading)] font-semibold leading-[var(--leading-heading)] tracking-tight text-[var(--fg)]",
        className,
      )}
      {...props}
    />
  );
}
