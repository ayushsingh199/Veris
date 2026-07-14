"use client";

import { motion } from "framer-motion";
import { ArrowDownRight, ArrowUpRight, type LucideIcon, Minus } from "lucide-react";

import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

export interface MetricCardProps {
  label: string;
  value: string;
  icon: LucideIcon;
  /** Percent change vs. the prior period. Positive is not always "good" — see `trendIsGood`. */
  delta?: number;
  /** Whether a positive delta should render green (true) or red (false, e.g. latency/cost). */
  trendIsGood?: boolean;
  isLoading?: boolean;
  className?: string;
}

/** An animated KPI tile used across the dashboard. */
export function MetricCard({
  label,
  value,
  icon: Icon,
  delta,
  trendIsGood = true,
  isLoading = false,
  className,
}: MetricCardProps) {
  if (isLoading) {
    return (
      <Card className={cn("overflow-hidden", className)}>
        <CardContent className="space-y-3 p-5">
          <Skeleton className="h-4 w-24" />
          <Skeleton className="h-8 w-20" />
        </CardContent>
      </Card>
    );
  }

  const hasDelta = typeof delta === "number" && Number.isFinite(delta);
  const isPositive = hasDelta && delta > 0;
  const isGood = hasDelta && (isPositive ? trendIsGood : !trendIsGood);

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, ease: "easeOut" }}
      whileHover={{ y: -2 }}
      className={className}
    >
      <Card className="overflow-hidden border-border/60 transition-colors hover:border-border">
        <CardContent className="p-5">
          <div className="flex items-center justify-between">
            <span className="text-sm font-medium text-muted-foreground">{label}</span>
            <div className="flex size-8 items-center justify-center rounded-lg bg-brand-muted text-brand">
              <Icon className="size-4" aria-hidden="true" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-2xl font-semibold tracking-tight">{value}</span>
            {hasDelta && (
              <span
                className={cn(
                  "flex items-center gap-0.5 text-xs font-medium",
                  isGood ? "text-emerald-600 dark:text-emerald-400" : "text-rose-600 dark:text-rose-400",
                  delta === 0 && "text-muted-foreground",
                )}
              >
                {delta === 0 ? (
                  <Minus className="size-3" aria-hidden="true" />
                ) : isPositive ? (
                  <ArrowUpRight className="size-3" aria-hidden="true" />
                ) : (
                  <ArrowDownRight className="size-3" aria-hidden="true" />
                )}
                {Math.abs(delta).toFixed(1)}%
              </span>
            )}
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}
