import type { Severity } from "@/types/api";

/** Base URL of the Veris REST API. Configurable per environment. */
export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

/** Whether this build should show the "simulated data" demo banner. */
export const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE === "true";

/** localStorage key the API key is persisted under. */
export const API_KEY_STORAGE_KEY = "veris_api_key";

/** localStorage key the onboarding-seen flag is persisted under. */
export const ONBOARDING_SEEN_STORAGE_KEY = "veris_onboarding_seen";

export const SEVERITY_ORDER: Severity[] = ["PASS", "WARNING", "CRITICAL"];

export const SEVERITY_LABEL: Record<Severity, string> = {
  PASS: "Pass",
  WARNING: "Warning",
  CRITICAL: "Critical",
};

/** Tailwind class fragments for each severity, used by <StatusBadge />. */
export const SEVERITY_CLASSES: Record<Severity, string> = {
  PASS: "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/20",
  WARNING: "bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/20",
  CRITICAL: "bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/20",
};

export interface NavItem {
  label: string;
  href: string;
  icon:
    | "dashboard"
    | "runs"
    | "regressions"
    | "prompts"
    | "datasets"
    | "reports"
    | "notifications"
    | "settings";
}

export const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", href: "/dashboard", icon: "dashboard" },
  { label: "Runs", href: "/runs", icon: "runs" },
  { label: "Regressions", href: "/regressions", icon: "regressions" },
  { label: "Prompts", href: "/prompts", icon: "prompts" },
  { label: "Datasets", href: "/datasets", icon: "datasets" },
  { label: "Reports", href: "/reports", icon: "reports" },
  { label: "Notifications", href: "/notifications", icon: "notifications" },
  { label: "Settings", href: "/settings", icon: "settings" },
];
