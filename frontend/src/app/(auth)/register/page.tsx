"use client";

import { rememberNextFromUrl, takeNext } from "@/lib/auth/next-path";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";
import { useForm, useWatch } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { Check } from "lucide-react";
import { AuthShell } from "@/components/auth/auth-shell";
import { PasswordInput } from "@/components/auth/password-input";
import { PasswordChecklist } from "@/components/auth/password-checklist";
import { GoogleAuthButton } from "@/components/auth/google-auth-button";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/providers/auth-provider";
import { ApiError } from "@/lib/api/client";
import { PASSWORD_HELP, passwordOk } from "@/lib/auth/password-rules";
import { setPendingVerifyEmail } from "@/lib/auth/session";
import { cn } from "@/lib/utils";

const schema = z
  .object({
    display_name: z.string().trim().min(1, "Enter your name").max(120),
    email: z.string().email("Enter a valid email"),
    password: z.string().refine(passwordOk, PASSWORD_HELP),
    confirm: z.string().min(1, "Type the password again"),
    accepted: z.boolean().refine((value) => value, {
      message: "Accept the terms and privacy policy to create an account",
    }),
  })
  .refine((values) => values.password === values.confirm, {
    path: ["confirm"],
    message: "The passwords do not match",
  });

type FormValues = z.infer<typeof schema>;

export default function RegisterPage() {
  const { register: registerAccount } = useAuth();
  const router = useRouter();
  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    mode: "onTouched",
    defaultValues: { display_name: "", email: "", password: "", confirm: "", accepted: false },
  });
  const [failure, setFailure] = useState<string | null>(null);
  const password = useWatch({ control: form.control, name: "password" });
  const confirm = useWatch({ control: form.control, name: "confirm" });
  const errors = form.formState.errors;
  const state = (name: "display_name" | "email" | "confirm" | "accepted") => ({
    "aria-invalid": Boolean(errors[name]),
    "aria-describedby": errors[name] ? `${name}-error` : undefined,
    className: cn(
      name === "accepted" && "h-5 w-5 shrink-0 accent-[var(--accent)]",
      errors[name] && "border-[var(--danger)]",
    ),
  });

  return (
    <AuthShell
      title="Create your account"
      subtitle="Free to join. Try the robot for 3 days on a demo account, no card needed."
    >
      <GoogleAuthButton first />
      <form
        noValidate
        className="space-y-4"
        onSubmit={form.handleSubmit(async (values) => {
          rememberNextFromUrl();
          setFailure(null);
          try {
            const pending = await registerAccount(values.email, values.password, values.display_name);
            if (typeof pending === "string" && pending) {
              setPendingVerifyEmail(values.email);
              toast.success(pending);
              router.replace(`/verify-email?email=${encodeURIComponent(values.email.trim().toLowerCase())}`);
              return;
            }
            toast.success("Account created");
            router.replace(takeNext());
          } catch (e) {
            if (e instanceof ApiError) {
              if (e.code === "email_already_registered" || e.status === 409) {
                toast.error(e.message);
                router.push("/login");
                return;
              }
            }
            // Stays on the page: a toast alone disappears before it is read.
            setFailure(e instanceof Error ? e.message : "Registration failed. Please try again.");
          }
        })}
      >
        <Field id="display_name" label="Full name" error={errors.display_name?.message}>
          <Input id="display_name" autoComplete="name" {...state("display_name")} {...form.register("display_name")} />
        </Field>
        <Field id="email" label="Email" error={errors.email?.message}>
          <Input
            id="email"
            type="email"
            inputMode="email"
            autoCapitalize="none"
            spellCheck={false}
            autoComplete="email"
            placeholder="you@example.com"
            {...state("email")}
            {...form.register("email")}
          />
        </Field>
        {/* The line under the box already says what is missing. */}
        <Field id="password" label="Password">
          <PasswordInput
            id="password"
            autoComplete="new-password"
            aria-invalid={Boolean(errors.password)}
            aria-describedby="password-rules"
            className={errors.password ? "border-[var(--danger)]" : undefined}
            {...form.register("password", { deps: confirm ? ["confirm"] : [] })}
          />
          <PasswordChecklist id="password-rules" value={password} />
        </Field>
        <Field id="confirm" label="Confirm password" error={errors.confirm?.message}>
          <PasswordInput id="confirm" autoComplete="new-password" {...state("confirm")} {...form.register("confirm")} />
          {confirm && confirm === password ? (
            <p className="flex items-center gap-1.5 text-xs text-[var(--success)]">
              <Check className="h-3.5 w-3.5" aria-hidden />
              Passwords match
            </p>
          ) : null}
        </Field>
        <div>
          <label className="flex min-h-11 cursor-pointer items-center gap-3 text-sm text-[var(--fg-muted)]">
            <input type="checkbox" {...state("accepted")} {...form.register("accepted")} />
            <span>
              I accept the{" "}
              <Link className="text-[var(--accent)] hover:underline" href="/terms" target="_blank">
                Terms
              </Link>{" "}
              and{" "}
              <Link className="text-[var(--accent)] hover:underline" href="/privacy" target="_blank">
                Privacy Policy
              </Link>
            </span>
          </label>
          {errors.accepted ? <Problem id="accepted-error">{errors.accepted.message}</Problem> : null}
        </div>
        {failure ? (
          <p
            role="alert"
            className="rounded-[var(--radius-sm)] border border-[var(--danger)] bg-[var(--danger-soft)] px-3 py-2 text-sm text-[var(--fg)]"
          >
            {failure}
          </p>
        ) : null}
        <Button className="qf-btn-hot h-11 w-full" type="submit" disabled={form.formState.isSubmitting}>
          {form.formState.isSubmitting ? "Creating account…" : "Create account"}
        </Button>
      </form>
      <p className="mt-4 text-center text-sm text-[var(--fg-muted)]">
        Already have an account?{" "}
        <Link href="/login" className="text-[var(--accent)]">
          Sign in
        </Link>
      </p>
    </AuthShell>
  );
}

function Problem({ id, children }: { id: string; children: ReactNode }) {
  return (
    <p id={id} role="alert" className="text-xs text-[var(--danger)]">
      {children}
    </p>
  );
}

function Field({ id, label, error, children }: { id: string; label: string; error?: string; children: ReactNode }) {
  return (
    <div className="space-y-2">
      <Label htmlFor={id}>{label}</Label>
      {children}
      {error ? <Problem id={`${id}-error`}>{error}</Problem> : null}
    </div>
  );
}
