import { QueryClient } from "@tanstack/react-query";

/**
 * Builds the shared TanStack Query client.
 *
 * A factory (not a module-level singleton) so each request/render gets its
 * own client on the server, while the browser still reuses one instance —
 * the pattern TanStack Query's own Next.js App Router guide recommends.
 */
export function makeQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,
        gcTime: 5 * 60_000,
        refetchOnWindowFocus: true,
        retry: 2,
      },
      mutations: {
        retry: 0,
      },
    },
  });
}
