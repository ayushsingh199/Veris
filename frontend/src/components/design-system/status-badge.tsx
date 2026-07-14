import { CheckCircle2, CircleAlert, CircleX, Clock, Loader2 } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { SEVERITY_CLASSES, SEVERITY_LABEL } from "@/lib/constants";
import { cn } from "@/lib/utils";
import type { Severity } from "@/types/api";

export type RunStatus = "succeeded" | "failed" | "running" | "pending";

const RUN_STATUS_CONFIG: Record<RunStatus, { label: string; className: string; icon: typeof CheckCircle2 }> = {
  succeeded: {
    label: "Succeeded",
    className: "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/20",
    icon: CheckCircle2,
  },
  failed: {
    label: "Failed",
    className: "bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/20",
    icon: CircleX,
  },
  running: {
    label: "Running",
    className: "bg-sky-500/15 text-sky-600 dark:text-sky-400 border-sky-500/20",
    icon: Loader2,
  },
  pending: {
    label: "Pending",
    className: "bg-muted text-muted-foreground border-border",
    icon: Clock,
  },
};

interface SeverityBadgeProps {
  severity: Severity | string;
  className?: string;
}

/** A severity-colored badge for PASS / WARNING / CRITICAL outcomes. */
export function SeverityBadge({ severity, className }: SeverityBadgeProps) {
  const key = (severity in SEVERITY_CLASSES ? severity : "PASS") as Severity;
  return (
    <Badge
      variant="outline"
      className={cn("gap-1 font-medium", SEVERITY_CLASSES[key], className)}
    >
      {key === "CRITICAL" && <CircleAlert className="size-3" aria-hidden="true" />}
      {SEVERITY_LABEL[key] ?? severity}
    </Badge>
  );
}

interface RunStatusBadgeProps {
  status: RunStatus;
  className?: string;
}

/** A status-colored badge for run lifecycle states, GitHub-Actions style. */
export function RunStatusBadge({ status, className }: RunStatusBadgeProps) {
  const config = RUN_STATUS_CONFIG[status];
  const Icon = config.icon;
  return (
    <Badge variant="outline" className={cn("gap-1 font-medium", config.className, className)}>
      <Icon className={cn("size-3", status === "running" && "animate-spin")} aria-hidden="true" />
      {config.label}
    </Badge>
  );
}
