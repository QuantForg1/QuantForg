import { redirect } from "next/navigation";

export default function CommunityPage() {
  redirect("/academy?tab=feed");
}
