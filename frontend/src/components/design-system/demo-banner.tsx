"use client";

import { Sparkles } from "lucide-react";

import { DEMO_MODE } from "@/lib/constants";

/** A persistent, unmissable banner shown whenever the app is running against simulated data. */
export function DemoBanner() {
  if (!DEMO_MODE) return null;
  return (
    <div className="flex items-center justify-center gap-1.5 bg-gradient-brand px-4 py-1.5 text-xs font-medium text-brand-foreground">
      <Sparkles className="size-3.5" aria-hidden="true" />
      Demo Mode — you&apos;re viewing simulated data. No API key or live model calls required.
    </div>
  );
}
