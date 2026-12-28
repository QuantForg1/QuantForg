import { readFile } from "node:fs/promises";
import { join } from "node:path";

export const OG_SIZE = { width: 1200, height: 630 };

export async function brandMark(): Promise<string> {
  const bytes = await readFile(join(process.cwd(), "public", "brand", "quantforg-mark-transparent-256.png"));
  return `data:image/png;base64,${Buffer.from(bytes).toString("base64")}`;
}

export function OgFrame({ mark, eyebrow, title, subtitle, chips }: { mark: string; eyebrow: string; title: string; subtitle: string; chips: string[] }) {
  return (
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        padding: "64px 72px",
        background: "linear-gradient(135deg, #061B35 0%, #0B2A4A 55%, #0E3B57 100%)",
        color: "#EAF6FF",
        fontFamily: "sans-serif",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
        {/* eslint-disable-next-line @next/next/no-img-element -- next/og renders plain img */}
        <img src={mark} width={56} height={56} alt="" />
        <span style={{ fontSize: 30, fontWeight: 700 }}>QuantForg Academy</span>
      </div>
      <div style={{ display: "flex", flexDirection: "column" }}>
        <span style={{ fontSize: 26, letterSpacing: 4, color: "#22D3EE", textTransform: "uppercase" }}>{eyebrow}</span>
        <span style={{ marginTop: 14, fontSize: title.length > 40 ? 64 : 76, fontWeight: 800, lineHeight: 1.05 }}>{title}</span>
        <span style={{ marginTop: 18, fontSize: 30, color: "#A9C3D9" }}>{subtitle}</span>
      </div>
      <div style={{ display: "flex", gap: 14 }}>
        {chips.map((c) => (
          <span key={c} style={{ display: "flex", padding: "10px 20px", borderRadius: 999, border: "2px solid #22D3EE", fontSize: 24, color: "#CFFAFE" }}>
            {c}
          </span>
        ))}
      </div>
    </div>
  );
}
