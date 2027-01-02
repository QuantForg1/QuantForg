"use client";

import { forwardRef, useState } from "react";
import { CODE_LENGTH, CODE_MAX, codeFrom } from "@/lib/auth/email-code";
import { cn } from "@/lib/utils";

/**
 * Six boxes drawn under one real input. One input is what makes paste, the
 * keyboard's clipboard suggestion and the phone's code autofill all work.
 */
export const CodeInput = forwardRef<
  HTMLInputElement,
  { value: string; onChange: (code: string) => void; disabled?: boolean; invalid?: boolean }
>(function CodeInput({ value, onChange, disabled, invalid }, ref) {
  const [focused, setFocused] = useState(false);
  const boxes = Math.max(CODE_LENGTH, value.length);
  const current = Math.min(value.length, boxes - 1);
  return (
    <div className="relative mx-auto w-full max-w-xs">
      <div className="flex gap-2" aria-hidden>
        {Array.from({ length: boxes }, (_, i) => (
          <span
            key={i}
            className={cn(
              "grid h-12 min-w-0 flex-1 place-items-center rounded-lg border bg-[var(--bg-elevated)] text-xl font-semibold tabular-nums transition-colors sm:h-14",
              invalid
                ? "border-[var(--danger)]"
                : focused && i === current
                  ? "border-[var(--accent)] ring-2 ring-[var(--ring)]"
                  : value[i]
                    ? "border-[var(--border-strong)]"
                    : "border-[var(--border)]",
              disabled && "opacity-60",
            )}
          >
            {value[i] ?? ""}
          </span>
        ))}
      </div>
      <input
        ref={ref}
        id="email-code"
        aria-label="Verification code"
        aria-invalid={invalid}
        aria-describedby={invalid ? "code-error" : undefined}
        type="text"
        inputMode="numeric"
        autoComplete="one-time-code"
        autoFocus
        disabled={disabled}
        value={value}
        // No maxLength: it would cut a pasted "123 456" or a whole message.
        onChange={(e) => onChange(e.target.value.replace(/\D/g, "").slice(0, CODE_MAX))}
        onPaste={(e) => {
          e.preventDefault();
          const code = codeFrom(e.clipboardData.getData("text"));
          if (code) onChange(code);
        }}
        onFocus={() => setFocused(true)}
        onBlur={() => setFocused(false)}
        className="absolute inset-0 h-full w-full cursor-text bg-transparent text-center text-transparent caret-transparent opacity-0 outline-none"
      />
    </div>
  );
});
