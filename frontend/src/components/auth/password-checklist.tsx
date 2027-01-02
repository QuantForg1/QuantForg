import { PASSWORD_RULES } from "@/lib/auth/password-rules";
import { cn } from "@/lib/utils";

/** One quiet line and a small bar; it says only what is still missing. */
export function PasswordChecklist({ value, id }: { value: string; id?: string }) {
  const missing = PASSWORD_RULES.filter((rule) => !rule.ok(value));
  const met = PASSWORD_RULES.length - missing.length;
  const done = missing.length === 0;
  return (
    <div className="pt-0.5">
      <div className="flex gap-1" aria-hidden>
        {PASSWORD_RULES.map((rule, i) => (
          <span
            key={rule.key}
            className={cn(
              "h-1 flex-1 rounded-full transition-colors",
              i >= met ? "bg-[var(--surface-3)]" : done ? "bg-[var(--success)]" : "bg-[var(--warning)]",
            )}
          />
        ))}
      </div>
      <p
        id={id}
        aria-live="polite"
        className={cn("mt-2 text-xs leading-relaxed", done ? "text-[var(--success)]" : "text-[var(--fg-muted)]")}
      >
        {done
          ? "Strong enough"
          : value
            ? `Add ${missing.map((rule) => rule.need).join(", ")}`
            : "8 or more characters, with a capital letter, a small letter, a number and a symbol."}
      </p>
    </div>
  );
}
