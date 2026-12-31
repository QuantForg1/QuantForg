"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { emailApi } from "@/lib/email/api";

/** The owner decides when this goes out. Two presses: Send, then Yes. */
export function ConnectInviteCard() {
  const qc = useQueryClient();
  const [asking, setAsking] = useState(false);
  const q = useQuery({ queryKey: ["connect-invite"], queryFn: emailApi.invitePreview, retry: false });
  const send = useMutation({
    mutationFn: (expected: number) => emailApi.inviteSend(expected),
    onSuccess: (r) => {
      setAsking(false);
      if (r.changed) toast.message(`The list changed: ${r.ready} people now. Check and press Send again.`);
      else if (typeof r.queued === "number")
        toast.success(
          r.queued
            ? `Sending to ${r.queued} people now. It finishes in about ${Math.max(1, Math.ceil((r.queued * 3) / 60))} min.`
            : "Nobody is waiting for an invite right now.",
        );
      else toast.success(`Sent to ${r.sent}${r.skipped ? `, skipped ${r.skipped}` : ""}.`);
      void qc.invalidateQueries({ queryKey: ["connect-invite"] });
    },
    onError: (e: Error) => {
      setAsking(false);
      toast.error(e.message);
    },
  });
  const ready = q.data?.ready ?? 0;
  return (
    <Card>
      <CardContent className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5">
        <div className="min-w-0">
          <h2 className="text-sm font-semibold text-[var(--fg)]">Invite people without an MT5 account</h2>
          <p className="mt-1 text-sm text-[var(--fg-muted)]">
            {q.isLoading
              ? "Counting…"
              : q.isError
                ? "The list is unavailable right now."
                : `${ready} ready now. ${q.data?.waiting ?? 0} got another email in the last ${q.data?.quiet_days ?? 2} days and wait. Each person gets it once.`}
          </p>
          <Link href="/admin/emails" className="mt-1 inline-block text-xs text-[var(--accent)]">
            Preview the email
          </Link>
        </div>
        {asking ? (
          <div className="flex shrink-0 gap-2">
            <Button variant="secondary" onClick={() => setAsking(false)} disabled={send.isPending}>
              No
            </Button>
            <Button onClick={() => send.mutate(ready)} disabled={send.isPending}>
              {send.isPending ? "Sending…" : `Yes, send to ${ready}`}
            </Button>
          </div>
        ) : (
          <Button className="shrink-0" onClick={() => setAsking(true)} disabled={!ready}>
            Send invite
          </Button>
        )}
      </CardContent>
    </Card>
  );
}
