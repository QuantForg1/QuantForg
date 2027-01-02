"use client";

import { useQuery } from "@tanstack/react-query";
import { identityApi } from "@/lib/api/endpoints";
import { asRecord, str } from "@/lib/desk";

/** One answer shared by the wallet and the verification page. */
export function useIdentity(fast = false) {
  return useQuery({
    queryKey: ["identity"],
    queryFn: identityApi.get,
    retry: 1,
    refetchOnWindowFocus: true,
    // Fast while the person is checking, slow while staff review.
    refetchInterval: (query) => {
      const state = str(asRecord(query.state.data).state, "");
      return state === "in_progress" || state === "not_started"
        ? fast
          ? 2_500
          : 8_000
        : state === "in_review"
          ? 30_000
          : false;
    },
  });
}
