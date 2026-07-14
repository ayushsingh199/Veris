import { ArrowRight } from "lucide-react";
import Link from "next/link";

import { Button } from "@/components/ui/button";

export function CtaSection() {
  return (
    <section className="mx-auto max-w-4xl px-6 py-24 text-center">
      <div className="glass-panel glow-brand rounded-3xl border px-8 py-16">
        <h2 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
          Ready to see it in demo mode?
        </h2>
        <p className="mx-auto mt-3 max-w-xl text-muted-foreground">
          Bundled sample data, no API key required. One command and you&apos;re looking at a fully
          populated dashboard.
        </p>
        <div className="mt-8">
          <Button asChild size="lg" className="gap-1.5">
            <Link href="/dashboard">
              Open the dashboard
              <ArrowRight className="size-4" />
            </Link>
          </Button>
        </div>
      </div>
    </section>
  );
}
