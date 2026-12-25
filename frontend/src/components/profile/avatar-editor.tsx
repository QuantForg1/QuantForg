"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { BadgeCheck, Camera, Loader2, Trash2 } from "lucide-react";
import { useRef } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { UserAvatar, useMyProfile } from "@/components/profile/user-avatar";
import { getAccessToken } from "@/lib/auth/session";
import { getRuntimeApiBaseUrl } from "@/lib/env";

const OUT = 512;

/** Centre-crop to a square and resize in the browser, so uploads are small and fast. */
async function toSquare(file: File): Promise<Blob> {
  const url = URL.createObjectURL(file);
  try {
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const i = new Image();
      i.onload = () => resolve(i);
      i.onerror = () => reject(new Error("This file is not a picture we can read."));
      i.src = url;
    });
    const side = Math.min(img.naturalWidth, img.naturalHeight);
    const sx = (img.naturalWidth - side) / 2;
    const sy = (img.naturalHeight - side) / 2;
    const size = Math.min(OUT, side);
    const canvas = document.createElement("canvas");
    canvas.width = size;
    canvas.height = size;
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("Your browser could not prepare the picture.");
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(img, sx, sy, side, side, 0, 0, size, size);
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.88));
    if (!blob) throw new Error("Your browser could not prepare the picture.");
    return blob;
  } finally {
    URL.revokeObjectURL(url);
  }
}

async function send(method: "POST" | "DELETE", body?: FormData) {
  const token = getAccessToken();
  const res = await fetch(`${getRuntimeApiBaseUrl()}/profile/avatar`, {
    method,
    body,
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
  });
  if (!res.ok) {
    let msg = "The photo could not be saved. Please try again.";
    try {
      const j = (await res.json()) as { error?: { message?: string } };
      if (j.error?.message) msg = j.error.message;
    } catch {
      /* keep default */
    }
    throw new Error(msg);
  }
}

export function AvatarEditor({ verified = false }: { verified?: boolean }) {
  const qc = useQueryClient();
  const { name, avatarUrl, email } = useMyProfile();
  const input = useRef<HTMLInputElement>(null);
  const upload = useMutation({
    mutationFn: async (file: File) => {
      if (!file.type.startsWith("image/")) throw new Error("Choose a picture (JPG, PNG or WEBP).");
      if (file.size > 15 * 1024 * 1024) throw new Error("That picture is over 15 MB. Choose a smaller one.");
      const blob = await toSquare(file);
      const fd = new FormData();
      fd.append("file", blob, "avatar.jpg");
      await send("POST", fd);
    },
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["profile"] });
      toast.success("Profile photo updated.");
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const remove = useMutation({
    mutationFn: () => send("DELETE"),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["profile"] });
      toast.success("Profile photo removed.");
    },
    onError: (e: Error) => toast.error(e.message),
  });
  const busy = upload.isPending || remove.isPending;

  return (
    <div className="flex min-w-0 items-center gap-4">
      <button
        type="button"
        onClick={() => input.current?.click()}
        disabled={busy}
        className="group relative shrink-0 rounded-full focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)]"
        aria-label="Change profile photo"
      >
        <UserAvatar name={name} src={avatarUrl} size={72} ring />
        <span className="absolute inset-0 flex items-center justify-center rounded-full bg-black/45 text-white opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100">
          {busy ? <Loader2 className="size-5 animate-spin" aria-hidden /> : <Camera className="size-5" aria-hidden />}
        </span>
        <span className="absolute -bottom-0.5 -right-0.5 flex size-7 items-center justify-center rounded-full border-2 border-[var(--bg-solid)] bg-[var(--accent)] text-[var(--accent-fg)] shadow">
          {busy ? <Loader2 className="size-3.5 animate-spin" aria-hidden /> : <Camera className="size-3.5" aria-hidden />}
        </span>
      </button>
      <div className="min-w-0 flex-1">
        <p className="flex min-w-0 items-center gap-1.5 text-base font-semibold text-[var(--fg)]">
          <span className="truncate">{name || "Your name"}</span>
          {verified ? (
            <BadgeCheck className="size-4 shrink-0 text-[var(--success)]" aria-label="Verified account" />
          ) : null}
        </p>
        <p className="truncate text-sm text-[var(--fg-muted)]">{email}</p>
        <div className="mt-2 flex flex-wrap gap-2">
          <Button type="button" size="sm" variant="secondary" onClick={() => input.current?.click()} disabled={busy}>
            {avatarUrl ? "Change photo" : "Add a photo"}
          </Button>
          {avatarUrl ? (
            <Button type="button" size="sm" variant="ghost" onClick={() => remove.mutate()} disabled={busy}>
              <Trash2 className="size-3.5" aria-hidden /> Remove
            </Button>
          ) : null}
        </div>
      </div>
      <input
        ref={input}
        type="file"
        accept="image/jpeg,image/png,image/webp,image/heic,image/heif"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          e.target.value = "";
          if (f) upload.mutate(f);
        }}
      />
    </div>
  );
}
