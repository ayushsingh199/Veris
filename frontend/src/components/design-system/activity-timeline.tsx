"use client";

import { motion } from "framer-motion";
import type { LucideIcon } from "lucide-react";

import { formatRelativeTime } from "@/lib/format";
import { cn } from "@/lib/utils";

export interface ActivityEvent {
  id: string;
  timestamp: string;
  title: string;
  description?: string;
  icon: LucideIcon;
  tone?: "default" | "success" | "warning" | "danger";
}

const TONE_CLASSES: Record<NonNullable<ActivityEvent["tone"]>, string> = {
  default: "bg-muted text-muted-foreground",
  success: "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400",
  warning: "bg-amber-500/15 text-amber-600 dark:text-amber-400",
  danger: "bg-rose-500/15 text-rose-600 dark:text-rose-400",
};

export interface ActivityTimelineProps {
  events: ActivityEvent[];
  className?: string;
}

/** A vertical activity feed combining runs, regressions, and other events chronologically. */
export function ActivityTimeline({ events, className }: ActivityTimelineProps) {
  return (
    <ol className={cn("relative space-y-5 border-l border-border pl-6", className)}>
      {events.map((event, index) => {
        const Icon = event.icon;
        return (
          <motion.li
            key={event.id}
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.25, delay: index * 0.03 }}
            className="relative"
          >
            <span
              className={cn(
                "absolute top-0.5 -left-[1.90rem] flex size-6 items-center justify-center rounded-full",
                TONE_CLASSES[event.tone ?? "default"],
              )}
            >
              <Icon className="size-3.5" aria-hidden="true" />
            </span>
            <p className="text-sm font-medium">{event.title}</p>
            {event.description && (
              <p className="text-sm text-muted-foreground">{event.description}</p>
            )}
            <time className="text-xs text-muted-foreground" dateTime={event.timestamp}>
              {formatRelativeTime(event.timestamp)}
            </time>
          </motion.li>
        );
      })}
    </ol>
  );
}
