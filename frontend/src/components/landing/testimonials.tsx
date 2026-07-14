"use client";

import { motion } from "framer-motion";
import { Star } from "lucide-react";

import { initials } from "@/lib/format";

const TESTIMONIALS = [
  {
    quote:
      "We caught a 12-point accuracy regression before it ever reached production. Veris paid for itself in the first week.",
    name: "Priya Nair",
    role: "ML Platform Lead, placeholder Co.",
  },
  {
    quote:
      "The regression viewer is the first tool where our whole team — eng and product — actually looks at the same diff.",
    name: "Marcus Webb",
    role: "Head of AI, placeholder Inc.",
  },
  {
    quote: "Command palette + keyboard shortcuts made this feel like a tool built by people who use it daily.",
    name: "Sofia Alvarez",
    role: "Staff Engineer, placeholder Labs",
  },
];

/** Placeholder testimonials — illustrative copy, not real customer quotes. */
export function Testimonials() {
  return (
    <section className="mx-auto max-w-6xl px-6 py-24">
      <div className="mx-auto mb-12 max-w-2xl text-center">
        <h2 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">
          Loved by teams shipping LLM features
        </h2>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {TESTIMONIALS.map((testimonial, index) => (
          <motion.figure
            key={testimonial.name}
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, margin: "-80px" }}
            transition={{ duration: 0.4, delay: index * 0.06 }}
            className="flex flex-col rounded-2xl border border-border p-6"
          >
            <div className="mb-3 flex gap-0.5 text-amber-400">
              {Array.from({ length: 5 }).map((_, starIndex) => (
                <Star key={starIndex} className="size-3.5 fill-current" />
              ))}
            </div>
            <blockquote className="flex-1 text-sm text-muted-foreground">
              &ldquo;{testimonial.quote}&rdquo;
            </blockquote>
            <figcaption className="mt-4 flex items-center gap-3">
              <span className="flex size-8 items-center justify-center rounded-full bg-brand-muted text-xs font-semibold text-brand">
                {initials(testimonial.name)}
              </span>
              <span>
                <p className="text-sm font-medium">{testimonial.name}</p>
                <p className="text-xs text-muted-foreground">{testimonial.role}</p>
              </span>
            </figcaption>
          </motion.figure>
        ))}
      </div>
    </section>
  );
}
