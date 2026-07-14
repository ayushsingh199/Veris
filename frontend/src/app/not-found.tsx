import { Compass } from "lucide-react";
import Link from "next/link";

import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="bg-grid-fade flex min-h-screen flex-col items-center justify-center gap-6 px-6 text-center">
      <div className="flex size-16 items-center justify-center rounded-2xl bg-brand-muted text-brand">
        <Compass className="size-8" aria-hidden="true" />
      </div>
      <div className="space-y-2">
        <p className="text-sm font-medium text-brand">404</p>
        <h1 className="text-3xl font-semibold tracking-tight text-balance">
          This page wandered off the golden path
        </h1>
        <p className="mx-auto max-w-md text-sm text-muted-foreground">
          The page you&apos;re looking for doesn&apos;t exist, was moved, or never ran an
          evaluation in the first place.
        </p>
      </div>
      <div className="flex items-center gap-3">
        <Button asChild>
          <Link href="/dashboard">Back to dashboard</Link>
        </Button>
        <Button asChild variant="outline">
          <Link href="/">Go home</Link>
        </Button>
      </div>
    </div>
  );
}
