"use client";

import { Check, Copy, Linkedin, Printer, Share2 } from "lucide-react";
import { useState } from "react";

type Props = { code: string; courseTitle: string; issuedAt: string; url: string };

export function linkedInAddUrl({ code, courseTitle, issuedAt, url }: Props): string {
  const d = new Date(issuedAt);
  const q = new URLSearchParams({
    startTask: "CERTIFICATION_NAME",
    name: courseTitle,
    organizationName: "QuantForg",
    certUrl: url,
    certId: code,
  });
  if (!Number.isNaN(d.getTime())) {
    q.set("issueYear", String(d.getUTCFullYear()));
    q.set("issueMonth", String(d.getUTCMonth() + 1));
  }
  return `https://www.linkedin.com/profile/add?${q.toString()}`;
}

const btn =
  "inline-flex h-10 items-center gap-2 rounded-md border border-[var(--border)] bg-[var(--surface-2)] px-3.5 text-sm font-medium text-[var(--fg)] transition hover:border-[var(--accent)]";

export function CertificateShare(p: Props) {
  const [copied, setCopied] = useState(false);
  const text = `I just earned my certificate in "${p.courseTitle}" at QuantForg Academy.`;
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(p.url);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      /* clipboard blocked */
    }
  };
  return (
    <div className="flex flex-wrap justify-center gap-2 print:hidden">
      <a href={linkedInAddUrl(p)} target="_blank" rel="noopener noreferrer" className={`${btn} border-[#0a66c2] bg-[#0a66c2] text-white hover:border-[#0a66c2] hover:bg-[#0958a8]`}>
        <Linkedin className="size-4" aria-hidden /> Add to LinkedIn
      </a>
      <a
        href={`https://twitter.com/intent/tweet?text=${encodeURIComponent(text)}&url=${encodeURIComponent(p.url)}`}
        target="_blank"
        rel="noopener noreferrer"
        className={btn}
      >
        <Share2 className="size-4" aria-hidden /> Share on X
      </a>
      <a href={`https://wa.me/?text=${encodeURIComponent(`${text} ${p.url}`)}`} target="_blank" rel="noopener noreferrer" className={btn}>
        <Share2 className="size-4" aria-hidden /> WhatsApp
      </a>
      <button type="button" onClick={copy} className={btn}>
        {copied ? <Check className="size-4" aria-hidden /> : <Copy className="size-4" aria-hidden />} {copied ? "Copied" : "Copy link"}
      </button>
      <button type="button" onClick={() => window.print()} className={btn}>
        <Printer className="size-4" aria-hidden /> Print / PDF
      </button>
    </div>
  );
}
