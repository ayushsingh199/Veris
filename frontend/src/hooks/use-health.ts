import { useQuery } from "@tanstack/react-query";

import { HealthClient } from "@/services/health-client";

export const healthKeys = {
  health: ["health"] as const,
  ready: ["ready"] as const,
  version: ["version"] as const,
};

export function useHealth() {
  return useQuery({
    queryKey: healthKeys.health,
    queryFn: HealthClient.getHealth,
    staleTime: 15_000,
    refetchInterval: 30_000,
  });
}

export function useReady() {
  return useQuery({
    queryKey: healthKeys.ready,
    queryFn: HealthClient.getReady,
    staleTime: 15_000,
    refetchInterval: 30_000,
  });
}

export function useVersion() {
  return useQuery({
    queryKey: healthKeys.version,
    queryFn: HealthClient.getVersion,
    staleTime: 5 * 60_000,
  });
}
