"use client";

import { takeNext } from "@/lib/auth/next-path";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { AuthShell } from "@/components/auth/auth-shell";
import { Button } from "@/components/ui/button";
import { authApi } from "@/lib/api/endpoints";
import { ApiError } from "@/lib/api/client";
import {
  clearPendingVerifyEmail,
  getPendingVerifyEmail,
  saveSession,
  setPendingVerifyEmail,
  type AuthSession,
} from "@/lib/auth/session";
import { useAuth } from "@/providers/auth-provider";
import { CodeInput } from "@/components/auth/code-input";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { CODE_LENGTH, codeFrom } from "@/lib/auth/email-code";
import { ClipboardPaste, Loader2 } from "lucide-react";

const RESEND_COOLDOWN_S = 60;

function mapVerifyError(err: unknown): string {
  if (!(err instanceof ApiError)) {
    return err instanceof Error ? err.message : "Verification failed";
  }
  const code = (err.code || "").toLowerCase();
  if (code.includes("expired") || err.message.toLowerCase().includes("expired")) {
    return "This code has expired. Request a new one.";
  }
  if (code.includes("rate") || err.status === 429) {
    return "Too many attempts. Wait a moment and try again.";
  }
  if (
    code.includes("otp") ||
    code.includes("token") ||
    code.includes("invalid") ||
    err.status === 400 ||
    err.status === 401
  ) {
    return "Invalid verification code. Check the digits and try again.";
  }
  return err.message || "Verification failed";
}

function VerifyForm() {
  const params = useSearchParams();
  const router = useRouter();
  const { refreshMe } = useAuth();
  const emailParam = params.get("email") || "";
  const [email, setEmail] = useState(() => emailParam || getPendingVerifyEmail() || "");
  const [askEmail] = useState(() => !email);
  const [code, setCode] = useState("");
  const input = useRef<HTMLInputElement | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [resending, setResending] = useState(false);
  const [cooldown, setCooldown] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const inFlight = useRef(false);

  useEffect(() => {
    if (emailParam) setPendingVerifyEmail(emailParam);
  }, [emailParam]);

  useEffect(() => {
    if (cooldown <= 0) return;
    const id = window.setInterval(() => {
      setCooldown((c) => Math.max(0, c - 1));
    }, 1000);
    return () => window.clearInterval(id);
  }, [cooldown]);

  const ready = Boolean(email.trim()) && code.length >= CODE_LENGTH;

  const complete = useCallback(
    async (session: AuthSession) => {
      saveSession(session, { remember: true });
      clearPendingVerifyEmail();
      setSuccess(true);
      toast.success("Email verified");
      try {
        await refreshMe();
      } catch {
        /* session already saved */
      }
      router.replace(takeNext());
    },
    [refreshMe, router],
  );

  const onVerify = async (code: string) => {
    if (!email.trim() || code.length < CODE_LENGTH || inFlight.current) return;
    inFlight.current = true;
    setSubmitting(true);
    setError(null);
    try {
      const result = await authApi.verifyEmail({
        email: email.trim().toLowerCase(),
        token: code,
        type: "email",
      });
      if (result && typeof result === "object" && "access_token" in result) {
        await complete(result as AuthSession);
        return;
      }
      toast.success("Email verified — sign in to continue");
      clearPendingVerifyEmail();
      router.replace("/login");
    } catch (err) {
      const message = mapVerifyError(err);
      setError(message);
      // Ready for another try straight away.
      setCode("");
      setTimeout(() => input.current?.focus(), 0);
    } finally {
      inFlight.current = false;
      setSubmitting(false);
    }
  };

  const onCode = (next: string) => {
    setError(null);
    setCode(next);
    // A whole code checks itself; nothing more to press.
    if (next.length === CODE_LENGTH && next !== code) void onVerify(next);
  };

  const onPasteButton = async () => {
    let found = "";
    try {
      found = codeFrom(await navigator.clipboard.readText());
    } catch {
      setError("Your browser did not allow pasting here. Press and hold the boxes, then choose Paste.");
      input.current?.focus();
      return;
    }
    if (found.length >= CODE_LENGTH) onCode(found);
    else setError("There is no code to paste. Copy the code from the email first.");
  };

  const onResend = async () => {
    if (!email.trim() || cooldown > 0 || resending) return;
    setResending(true);
    setError(null);
    try {
      const result = await authApi.resendVerification(email.trim().toLowerCase());
      toast.success(result.message || "If verification is needed, a new code was sent.");
      setCooldown(RESEND_COOLDOWN_S);
      setCode("");
    } catch (err) {
      if (err instanceof ApiError && err.status === 429) {
        setError("Too many requests. Please wait before requesting another code.");
        setCooldown(RESEND_COOLDOWN_S);
      } else {
        // Anti-enumeration: still show generic success-ish message
        toast.success("If verification is needed, a new code was sent.");
        setCooldown(RESEND_COOLDOWN_S);
      }
    } finally {
      setResending(false);
    }
  };

  return (
    <form
      className="space-y-5"
      onSubmit={(e) => {
        e.preventDefault();
        void onVerify(code);
      }}
    >
      {askEmail ? (
        <div className="space-y-2">
          <Label htmlFor="verify-email">Email</Label>
          <Input
            id="verify-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
          />
        </div>
      ) : (
        <p className="text-center text-sm leading-relaxed text-[var(--fg-muted)]">
          We sent it to <span className="break-all font-medium text-[var(--fg)]">{email}</span>.{" "}
          <Link href="/register" className="text-[var(--accent)] hover:underline">
            Change
          </Link>
        </p>
      )}

      <CodeInput ref={input} value={code} onChange={onCode} disabled={submitting || success} invalid={Boolean(error)} />

      <div className="flex justify-center">
        <Button
          type="button"
          variant="ghost"
          size="sm"
          disabled={submitting || success}
          onClick={() => void onPasteButton()}
        >
          <ClipboardPaste className="h-4 w-4" aria-hidden />
          Paste code
        </Button>
      </div>

      {error ? (
        <p id="code-error" className="text-center text-sm text-[var(--danger)]" role="alert">
          {error}
        </p>
      ) : null}

      <Button className="h-11 w-full sm:h-11" type="submit" disabled={!ready || submitting || success}>
        {submitting || success ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : null}
        {success ? "Opening your account" : submitting ? "Checking" : "Verify email"}
      </Button>

      <div className="text-center text-sm text-[var(--fg-muted)]">
        <p>No email? Look in your spam folder, or</p>
        <button
          type="button"
          className="px-3 font-medium text-[var(--accent)] hover:underline disabled:text-[var(--fg-muted)] disabled:no-underline"
          disabled={!email.trim() || cooldown > 0 || resending || success}
          onClick={() => void onResend()}
        >
          {resending ? "Sending" : cooldown > 0 ? `send a new code in ${cooldown}s` : "send a new code"}
        </button>
      </div>
      <p className="border-t border-[var(--border)] pt-4 text-center text-sm">
        <Link href="/login" className="text-[var(--accent)] hover:underline">
          Back to sign in
        </Link>
      </p>
    </form>
  );
}

export default function VerifyEmailPage() {
  return (
    <AuthShell title="Check your email" subtitle="Enter the 6-digit code to confirm your address.">
      <Suspense fallback={<p className="text-sm text-[var(--fg-muted)]">Loading…</p>}>
        <VerifyForm />
      </Suspense>
    </AuthShell>
  );
}
