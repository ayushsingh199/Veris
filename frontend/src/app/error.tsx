"use client";

import { RefreshCcw, TriangleAlert } from "lucide-react";
import Link from "next/link";
import { useEffect } from "react";

import { Button } from "@/components/ui/button";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error(error);
  }, [error]);

  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 px-6 text-center">
      <div className="flex size-16 items-center justify-center rounded-2xl bg-destructive/10 text-destructive">
        <TriangleAlert className="size-8" aria-hidden="true" />
      </div>
      <div className="space-y-2">
        <p className="text-sm font-medium text-destructive">500</p>
        <h1 className="text-3xl font-semibold tracking-tight text-balance">
          Something broke on our end
        </h1>
        <p className="mx-auto max-w-md text-sm text-muted-foreground">
          {error.message || "An unexpected error occurred while rendering this page."}
        </p>
      </div>
      <div className="flex items-center gap-3">
        <Button onClick={reset} className="gap-1.5">
          <RefreshCcw className="size-3.5" aria-hidden="true" />
          Try again
        </Button>
        <Button asChild variant="outline">
          <Link href="/dashboard">Back to dashboard</Link>
        </Button>
      </div>
    </div>
  );
}
