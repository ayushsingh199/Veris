"use client";

import { CheckCircle2, CircleX, KeyRound, Layers, Monitor, Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";
import { useState } from "react";
import { toast } from "sonner";

import { ErrorState } from "@/components/design-system/error-state";
import { PageHeader } from "@/components/design-system/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { useConfig } from "@/hooks/use-config";
import { useHealth, useReady, useVersion } from "@/hooks/use-health";
import { useAuth } from "@/providers/auth-provider";
import { cn } from "@/lib/utils";

const THEME_OPTIONS = [
  { value: "light", label: "Light", icon: Sun },
  { value: "dark", label: "Dark", icon: Moon },
  { value: "system", label: "System", icon: Monitor },
] as const;

export default function SettingsPage() {
  const configQuery = useConfig();
  const versionQuery = useVersion();
  const readyQuery = useReady();
  const healthQuery = useHealth();
  const { theme, setTheme } = useTheme();
  const { apiKey, setApiKey, clearApiKey } = useAuth();
  const [keyInput, setKeyInput] = useState("");

  function handleSaveKey() {
    setApiKey(keyInput.trim() || null);
    toast.success(keyInput.trim() ? "API key saved" : "API key cleared");
    setKeyInput("");
  }

  if (configQuery.error) {
    return <ErrorState error={configQuery.error} onRetry={() => configQuery.refetch()} />;
  }

  const config = configQuery.data;

  return (
    <div className="space-y-6">
      <PageHeader title="Settings" description="Configuration, authentication, and system diagnostics." />

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Environment & profile</CardTitle>
            <CardDescription>Read-only — set via VERIS_ENVIRONMENT on the API.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            {configQuery.isLoading && <Skeleton className="h-24 w-full" />}
            {config && (
              <>
                <Row label="Profile" value={<Badge variant="secondary">{config.environment}</Badge>} />
                <Row label="Log level" value={config.log_level} />
                <Row label="Log format" value={config.log_format} />
              </>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">LLM provider</CardTitle>
            <CardDescription>The default registered provider for new evaluations.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            {configQuery.isLoading && <Skeleton className="h-16 w-full" />}
            {config && <Row label="Provider" value={<Badge>{config.llm_provider}</Badge>} />}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Storage</CardTitle>
            <CardDescription>Persistent RunStore backend status.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            {configQuery.isLoading && <Skeleton className="h-16 w-full" />}
            {config && (
              <Row
                label="Backend configured"
                value={
                  config.storage_backend_configured ? (
                    <Badge className="gap-1 bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
                      <CheckCircle2 className="size-3" /> Yes
                    </Badge>
                  ) : (
                    <Badge variant="outline" className="gap-1">
                      <CircleX className="size-3" /> No
                    </Badge>
                  )
                }
              />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Notifications</CardTitle>
            <CardDescription>Enabled channels and configured providers.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            {configQuery.isLoading && <Skeleton className="h-20 w-full" />}
            {config && (
              <>
                <Row
                  label="Channels"
                  value={
                    <div className="flex flex-wrap justify-end gap-1">
                      {config.notifications_enabled_channels.length === 0 ? (
                        <span className="text-muted-foreground">None</span>
                      ) : (
                        config.notifications_enabled_channels.map((channel) => (
                          <Badge key={channel} variant="secondary">
                            {channel}
                          </Badge>
                        ))
                      )}
                    </div>
                  }
                />
                <Row
                  label="Slack configured"
                  value={config.notifications_slack_configured ? "Yes" : "No"}
                />
                <Row
                  label="Webhook configured"
                  value={config.notifications_webhook_configured ? "Yes" : "No"}
                />
              </>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <KeyRound className="size-4" />
              API key
            </CardTitle>
            <CardDescription>
              Sent as <code>X-API-Key</code> on every request. Stored only in this browser.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex items-center justify-between text-sm">
              <span className="text-muted-foreground">Current mode</span>
              <Badge variant="outline">{config?.auth_mode ?? "…"}</Badge>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-muted-foreground">Key set</span>
              <span>{apiKey ? "•".repeat(8) : "None"}</span>
            </div>
            <div className="flex gap-2">
              <Label htmlFor="api-key" className="sr-only">
                API key
              </Label>
              <Input
                id="api-key"
                type="password"
                placeholder="Enter API key"
                value={keyInput}
                onChange={(event) => setKeyInput(event.target.value)}
              />
              <Button onClick={handleSaveKey}>Save</Button>
            </div>
            {apiKey && (
              <Button variant="ghost" size="sm" onClick={clearApiKey} className="text-destructive">
                Clear stored key
              </Button>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Layers className="size-4" />
              Appearance
            </CardTitle>
            <CardDescription>Persisted to this browser via next-themes.</CardDescription>
          </CardHeader>
          <CardContent className="flex gap-2">
            {THEME_OPTIONS.map((option) => {
              const Icon = option.icon;
              const active = theme === option.value;
              return (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => setTheme(option.value)}
                  className={cn(
                    "flex flex-1 flex-col items-center gap-1.5 rounded-lg border px-3 py-3 text-xs font-medium transition-colors",
                    active ? "border-brand bg-brand-muted text-brand" : "border-border hover:bg-muted",
                  )}
                >
                  <Icon className="size-4" />
                  {option.label}
                </button>
              );
            })}
          </CardContent>
        </Card>
      </div>

      <Separator />

      <Card>
        <CardHeader>
          <CardTitle className="text-base">System diagnostics</CardTitle>
          <CardDescription>Live health, readiness, and build information.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3 text-sm">
          <Row
            label="Liveness"
            value={
              healthQuery.data?.status === "ok" ? (
                <Badge className="gap-1 bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
                  <CheckCircle2 className="size-3" /> ok
                </Badge>
              ) : (
                <Skeleton className="h-5 w-16" />
              )
            }
          />
          {readyQuery.data?.checks.map((check) => (
            <Row
              key={check.name}
              label={check.name}
              value={
                check.healthy ? (
                  <Badge className="gap-1 bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
                    <CheckCircle2 className="size-3" /> healthy
                  </Badge>
                ) : (
                  <Badge variant="outline" className="gap-1 text-destructive">
                    <CircleX className="size-3" /> {check.detail ?? "unhealthy"}
                  </Badge>
                )
              }
            />
          ))}
          {versionQuery.data && (
            <>
              <Row label="Version" value={versionQuery.data.version} />
              <Row label="API version" value={versionQuery.data.api_version} />
              <Row label="Git SHA" value={versionQuery.data.git_sha ?? "unknown"} />
              <Row label="Schema / migration" value={`${versionQuery.data.schema_version} / ${versionQuery.data.migration_version}`} />
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-4">
      <span className="text-muted-foreground">{label}</span>
      <span className="font-medium">{value}</span>
    </div>
  );
}
