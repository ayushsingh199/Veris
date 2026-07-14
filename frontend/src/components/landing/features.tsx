"use client";

import { motion } from "framer-motion";
import {
  Command,
  Database,
  FileBarChart,
  GitCompareArrows,
  MessageSquareText,
  ShieldCheck,
} from "lucide-react";

const FEATURES = [
  {
    icon: GitCompareArrows,
    title: "Regression detection",
    description:
      "Every candidate run is diffed against a resolved baseline — metric deltas, severity, and per-record output changes, side by side.",
  },
  {
    icon: MessageSquareText,
    title: "Prompt version control",
    description: "Browse every prompt revision, diff system prompts, and inspect bundled few-shot examples.",
  },
  {
    icon: Database,
    title: "Golden dataset explorer",
    description: "Search, filter, and audit the ground-truth records every evaluation is scored against.",
  },
  {
    icon: FileBarChart,
    title: "Standalone HTML reports",
    description: "Every run renders a shareable, chart-rich report you can preview, download, or fullscreen.",
  },
  {
    icon: ShieldCheck,
    title: "CI/CD gating",
    description: "Block merges on critical regressions automatically, with PR comments and commit statuses.",
  },
  {
    icon: Command,
    title: "Command palette",
    description: "⌘K to jump to any run, prompt, report, or setting — built for keyboard-first workflows.",
  },
];

export function Features() {
  return (
    <section id="features" className="mx-auto max-w-6xl px-6 py-24">
      <div className="mx-auto mb-12 max-w-2xl text-center">
        <h2 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
          Everything you need to trust a model change
        </h2>
        <p className="mt-3 text-muted-foreground">
          Built on top of Veris&apos;s evaluation, regression, reporting, and notification engines.
        </p>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map((feature, index) => (
          <motion.div
            key={feature.title}
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-80px" }}
            transition={{ duration: 0.4, delay: index * 0.05 }}
            className="rounded-2xl border border-border p-6 transition-colors hover:border-ring"
          >
            <div className="mb-4 flex size-10 items-center justify-center rounded-xl bg-brand-muted text-brand">
              <feature.icon className="size-5" aria-hidden="true" />
            </div>
            <h3 className="font-semibold">{feature.title}</h3>
            <p className="mt-1.5 text-sm text-muted-foreground">{feature.description}</p>
          </motion.div>
        ))}
      </div>
    </section>
  );
}
