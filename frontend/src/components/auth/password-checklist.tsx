import { Check, Circle } from "lucide-react";
import { PASSWORD_RULES } from "@/lib/auth/password-rules";
import { cn } from "@/lib/utils";

/** Live list of password rules; each one turns green once it is met. */
export function PasswordChecklist({ value, id }: { value: string; id?: string }) {
  return (
    <ul id={id} className="grid gap-1 pt-1 text-xs sm:grid-cols-2" aria-label="Password rules">
      {PASSWORD_RULES.map((rule) => {
        const ok = rule.ok(value);
        const Icon = ok ? Check : Circle;
        return (
          <li
            key={rule.key}
            className={cn("flex items-center gap-1.5", ok ? "text-[var(--success)]" : "text-[var(--fg-muted)]")}
          >
            <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden />
            <span>{rule.label}</span>
            <span className="sr-only">{ok ? "done" : "missing"}</span>
          </li>
        );
      })}
    </ul>
  );
}
