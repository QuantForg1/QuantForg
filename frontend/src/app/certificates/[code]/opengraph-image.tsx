import { ImageResponse } from "next/og";
import { fetchCertificate, soft } from "@/lib/courses/server";
import { OG_SIZE, OgFrame, brandMark } from "@/lib/courses/og";

export const size = OG_SIZE;
export const contentType = "image/png";
export const revalidate = 3600;
export const alt = "QuantForg Academy certificate";

export default async function Image({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const [c, mark] = await Promise.all([soft(() => fetchCertificate(code)), brandMark()]);
  return new ImageResponse(
    (
      <OgFrame
        mark={mark}
        eyebrow="Verified certificate"
        title={c?.course_title ?? "Certificate of completion"}
        subtitle={c ? `Completed by ${c.name}` : "QuantForg Academy"}
        chips={c ? [`${c.lesson_count} lessons`, "Final exam passed", c.code] : ["QuantForg Academy"]}
      />
    ),
    { ...OG_SIZE },
  );
}
