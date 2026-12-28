import { ImageResponse } from "next/og";
import { fetchCourse, soft } from "@/lib/courses/server";
import { OG_SIZE, OgFrame, brandMark } from "@/lib/courses/og";

export const size = OG_SIZE;
export const contentType = "image/png";
export const revalidate = 3600;
export const alt = "QuantForg Academy course";

export default async function Image({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const [data, mark] = await Promise.all([soft(() => fetchCourse(slug)), brandMark()]);
  const c = data?.course;
  const lessons = data ? data.lessons.filter((l) => l.kind !== "exam").length : 0;
  return new ImageResponse(
    (
      <OgFrame
        mark={mark}
        eyebrow={c ? `${c.level} course · free` : "Free forex course"}
        title={c?.title ?? "Forex Trading Academy"}
        subtitle={c?.subtitle ?? "From beginner to professional"}
        chips={[lessons ? `${lessons} lessons` : "Lessons", "Quizzes", "Final exam", "Certificate"]}
      />
    ),
    { ...OG_SIZE },
  );
}
