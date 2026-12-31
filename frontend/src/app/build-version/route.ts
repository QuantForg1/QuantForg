export const dynamic = "force-static";

/** The version that is live now; open pages compare it with their own. */
export function GET() {
  return Response.json(
    { version: process.env.NEXT_PUBLIC_BUILD_SHA ?? "" },
    { headers: { "Cache-Control": "public, max-age=0, must-revalidate" } },
  );
}
