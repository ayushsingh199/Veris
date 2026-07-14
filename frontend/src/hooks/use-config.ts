import { useQuery } from "@tanstack/react-query";

import { ConfigClient } from "@/services/config-client";

export function useConfig() {
  return useQuery({
    queryKey: ["config"] as const,
    queryFn: ConfigClient.get,
    staleTime: 60_000,
  });
}
