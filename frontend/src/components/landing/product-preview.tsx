import { BadgeCheck, Bell, Gauge, GitCompareArrows } from "lucide-react";

const METRICS = [
  { label: "Total evaluations", value: "1,284", icon: Gauge },
  { label: "Pass rate", value: "97.2%", icon: BadgeCheck },
  { label: "Active regressions", value: "2", icon: GitCompareArrows },
  { label: "Alerts today", value: "5", icon: Bell },
];

/** A schematic illustration of the dashboard's shape — not a live screenshot. */
export function ProductPreview() {
  return (
    <div className="glass-panel overflow-hidden rounded-2xl border shadow-2xl shadow-black/10">
      <div className="flex items-center gap-1.5 border-b border-border px-4 py-3">
        <span className="size-2.5 rounded-full bg-rose-400/70" />
        <span className="size-2.5 rounded-full bg-amber-400/70" />
        <span className="size-2.5 rounded-full bg-emerald-400/70" />
        <span className="ml-3 text-xs text-muted-foreground">veris.studio/dashboard</span>
      </div>
      <div className="grid grid-cols-[auto_1fr]">
        <div className="hidden w-40 shrink-0 space-y-2 border-r border-border p-4 sm:block">
          {["Dashboard", "Runs", "Regressions", "Prompts", "Reports"].map((item, index) => (
            <div
              key={item}
              className={`rounded-md px-2 py-1.5 text-xs font-medium ${index === 0 ? "bg-brand-muted text-brand" : "text-muted-foreground"}`}
            >
              {item}
            </div>
          ))}
        </div>
        <div className="space-y-4 p-5">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            {METRICS.map((metric) => (
              <div key={metric.label} className="rounded-xl border border-border p-3 text-left">
                <metric.icon className="mb-2 size-4 text-brand" />
                <p className="text-[10px] text-muted-foreground">{metric.label}</p>
                <p className="text-lg font-semibold">{metric.value}</p>
              </div>
            ))}
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="col-span-2 rounded-xl border border-border p-4">
              <p className="mb-3 text-xs font-medium text-muted-foreground">Accuracy trend</p>
              <svg viewBox="0 0 300 80" className="h-20 w-full">
                <polyline
                  fill="none"
                  stroke="url(#preview-gradient)"
                  strokeWidth="3"
                  strokeLinecap="round"
                  points="0,60 40,55 80,40 120,45 160,25 200,30 240,15 280,20"
                />
                <defs>
                  <linearGradient id="preview-gradient" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stopColor="#8b5cf6" />
                    <stop offset="100%" stopColor="#38bdf8" />
                  </linearGradient>
                </defs>
              </svg>
            </div>
            <div className="rounded-xl border border-border p-4">
              <p className="mb-3 text-xs font-medium text-muted-foreground">Recent alerts</p>
              <div className="space-y-2">
                <div className="h-2 w-full rounded-full bg-rose-500/20" />
                <div className="h-2 w-3/4 rounded-full bg-amber-500/20" />
                <div className="h-2 w-1/2 rounded-full bg-muted" />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
