"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { AlertTriangle, Bell, BellOff, Send } from "lucide-react";
import { useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";

import { EmptyState } from "@/components/design-system/empty-state";
import { ErrorState } from "@/components/design-system/error-state";
import { PageHeader } from "@/components/design-system/page-header";
import { SearchBox } from "@/components/design-system/search-box";
import { SeverityBadge } from "@/components/design-system/status-badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { useSendTestNotification } from "@/hooks/use-notifications";
import { useRegressions } from "@/hooks/use-regressions";
import { useDebouncedValue } from "@/hooks/use-debounced-value";
import { formatDate } from "@/lib/format";
import type { Severity } from "@/types/api";

const testNotificationSchema = z.object({
  title: z.string().min(1, "Title is required"),
  body: z.string().min(1, "Body is required"),
  severity: z.enum(["PASS", "WARNING", "CRITICAL"]),
});

type TestNotificationForm = z.infer<typeof testNotificationSchema>;

export default function NotificationsPage() {
  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search);
  const regressionsQuery = useRegressions({ limit: 100 });
  const sendTest = useSendTestNotification();

  const { register, handleSubmit, formState, reset } = useForm<TestNotificationForm>({
    resolver: zodResolver(testNotificationSchema),
    defaultValues: {
      title: "Veris Studio test notification",
      body: "This is a test notification triggered from the Notification Center.",
      severity: "WARNING",
    },
  });

  const alerts = useMemo(() => {
    const items = (regressionsQuery.data?.items ?? []).filter(
      (regression) => regression.overall_severity !== "PASS",
    );
    const needle = debouncedSearch.trim().toLowerCase();
    const filtered = needle
      ? items.filter((regression) => regression.task_name.toLowerCase().includes(needle))
      : items;
    return [...filtered].sort(
      (a, b) => new Date(b.compared_at).getTime() - new Date(a.compared_at).getTime(),
    );
  }, [regressionsQuery.data, debouncedSearch]);

  function onSubmit(values: TestNotificationForm) {
    sendTest.mutate(values, {
      onSuccess: (response) => {
        toast.success(`Test notification queued (${response.dedup_key})`);
        reset(values);
      },
      onError: (error) => toast.error(error instanceof Error ? error.message : "Failed to send"),
    });
  }

  if (regressionsQuery.error) {
    return <ErrorState error={regressionsQuery.error} onRetry={() => regressionsQuery.refetch()} />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Notifications"
        description="Alerts raised by regression comparisons, plus a composer to test the notification platform."
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <SearchBox value={search} onChange={setSearch} placeholder="Filter alerts by task…" />

          {regressionsQuery.isLoading && <Skeleton className="h-64 w-full rounded-xl" />}

          {!regressionsQuery.isLoading && alerts.length === 0 && (
            <EmptyState icon={BellOff} title="No alerts" description="Every recent comparison passed." />
          )}

          {alerts.length > 0 && (
            <Accordion type="single" collapsible className="rounded-xl border border-border">
              {alerts.map((alert) => (
                <AccordionItem key={alert.comparison_id} value={alert.comparison_id} className="px-4">
                  <AccordionTrigger>
                    <div className="flex flex-1 items-center gap-3">
                      <SeverityBadge severity={alert.overall_severity as Severity} />
                      <span className="font-medium">{alert.task_name}</span>
                      <span className="ml-auto text-xs text-muted-foreground">
                        {formatDate(alert.compared_at)}
                      </span>
                    </div>
                  </AccordionTrigger>
                  <AccordionContent className="space-y-1 text-sm text-muted-foreground">
                    <p>
                      {alert.rules_failed} rule(s) failed, {alert.rules_passed} passed —{" "}
                      {(alert.overall_regression_score * 100).toFixed(1)}% regression score.
                    </p>
                    <p className="font-mono text-xs">
                      {alert.baseline_run_id.slice(0, 10)} → {alert.candidate_run_id.slice(0, 10)}
                    </p>
                  </AccordionContent>
                </AccordionItem>
              ))}
            </Accordion>
          )}
        </div>

        <Card className="h-fit">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Bell className="size-4" />
              Send test notification
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="title">Title</Label>
                <Input id="title" {...register("title")} />
                {formState.errors.title && (
                  <p className="text-xs text-destructive">{formState.errors.title.message}</p>
                )}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="body">Body</Label>
                <Textarea id="body" rows={3} {...register("body")} />
                {formState.errors.body && (
                  <p className="text-xs text-destructive">{formState.errors.body.message}</p>
                )}
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="severity">Severity</Label>
                <select
                  id="severity"
                  {...register("severity")}
                  className="w-full rounded-md border border-input bg-transparent px-3 py-1.5 text-sm shadow-xs"
                >
                  <option value="PASS">PASS</option>
                  <option value="WARNING">WARNING</option>
                  <option value="CRITICAL">CRITICAL</option>
                </select>
              </div>
              <Button type="submit" disabled={sendTest.isPending} className="w-full gap-1.5">
                <Send className="size-3.5" />
                {sendTest.isPending ? "Sending…" : "Send test notification"}
              </Button>
              <p className="flex items-start gap-1.5 text-xs text-muted-foreground">
                <AlertTriangle className="mt-0.5 size-3 shrink-0" />
                Dispatches through whatever channels are configured in Settings.
              </p>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
