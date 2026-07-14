"use client";

import { motion } from "framer-motion";
import { ArrowRight } from "lucide-react";

const LAYERS = [
  { name: "Prompts & golden dataset", detail: "Versioned YAML/JSON, git-tracked" },
  { name: "Evaluation engine", detail: "Task-agnostic runner, pluggable metrics" },
  { name: "Regression engine", detail: "Baseline selection, diffing, severity" },
  { name: "Storage", detail: "SQLAlchemy RunStore, swappable backend" },
  { name: "Reporting & notifications", detail: "HTML reports, alert policies" },
  { name: "Pipeline & REST API", detail: "CI/CD gating, FastAPI, Veris Studio" },
];

export function ArchitectureOverview() {
  return (
    <section id="architecture" className="border-t border-border bg-muted/30 px-6 py-24">
      <div className="mx-auto max-w-5xl">
        <div className="mx-auto mb-12 max-w-2xl text-center">
          <h2 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
            One clean architecture, top to bottom
          </h2>
          <p className="mt-3 text-muted-foreground">
            Every layer composes the one below it. Veris Studio is the top layer — it adds zero
            business logic, only a REST-backed product experience.
          </p>
        </div>

        <div className="flex flex-col items-stretch gap-3">
          {LAYERS.map((layer, index) => (
            <motion.div
              key={layer.name}
              initial={{ opacity: 0, x: -12 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true, margin: "-80px" }}
              transition={{ duration: 0.35, delay: index * 0.06 }}
              className="flex items-center gap-4 rounded-xl border border-border bg-background px-5 py-3.5"
            >
              <span className="flex size-7 shrink-0 items-center justify-center rounded-full bg-brand-muted text-xs font-semibold text-brand">
                {index + 1}
              </span>
              <div className="min-w-0 flex-1">
                <p className="font-medium">{layer.name}</p>
                <p className="text-sm text-muted-foreground">{layer.detail}</p>
              </div>
              {index < LAYERS.length - 1 && (
                <ArrowRight className="hidden size-4 shrink-0 text-muted-foreground sm:block" aria-hidden="true" />
              )}
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
