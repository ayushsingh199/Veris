"use client";

import {
  Bell,
  Database,
  FileText,
  Gauge,
  GitCompareArrows,
  Keyboard,
  LayoutDashboard,
  Loader2,
  Moon,
  MessageSquareText,
  Settings,
  Sun,
} from "lucide-react";
import { useTheme } from "next-themes";
import { useRouter } from "next/navigation";
import { useState } from "react";

import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
} from "@/components/ui/command";
import { usePrompts } from "@/hooks/use-prompts";
import { useRuns } from "@/hooks/use-runs";
import { NAV_ITEMS } from "@/lib/constants";

const NAV_ICONS = {
  dashboard: LayoutDashboard,
  runs: Gauge,
  regressions: GitCompareArrows,
  prompts: MessageSquareText,
  datasets: Database,
  reports: FileText,
  notifications: Bell,
  settings: Settings,
} as const;

interface CommandPaletteProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onShowShortcuts: () => void;
}

/** The ⌘K / Ctrl+K Raycast-style global command palette. */
export function CommandPalette({ open, onOpenChange, onShowShortcuts }: CommandPaletteProps) {
  const router = useRouter();
  const { setTheme } = useTheme();
  const [search, setSearch] = useState("");

  const runsQuery = useRuns({ limit: 5 });
  const promptsQuery = usePrompts();

  function go(href: string) {
    onOpenChange(false);
    setSearch("");
    router.push(href);
  }

  return (
    <CommandDialog
      open={open}
      onOpenChange={onOpenChange}
      title="Command Palette"
      description="Search runs, prompts, reports, datasets, and settings"
    >
      <CommandInput
        placeholder="Search runs, prompts, reports, settings…"
        value={search}
        onValueChange={setSearch}
      />
      <CommandList>
        <CommandEmpty>No results found.</CommandEmpty>

        <CommandGroup heading="Navigate">
          {NAV_ITEMS.map((item) => {
            const Icon = NAV_ICONS[item.icon];
            return (
              <CommandItem key={item.href} onSelect={() => go(item.href)}>
                <Icon className="size-4" aria-hidden="true" />
                {item.label}
              </CommandItem>
            );
          })}
        </CommandGroup>

        <CommandSeparator />

        <CommandGroup heading="Recent runs">
          {runsQuery.isLoading && (
            <CommandItem disabled>
              <Loader2 className="size-4 animate-spin" aria-hidden="true" />
              Loading runs…
            </CommandItem>
          )}
          {runsQuery.data?.items.map((run) => (
            <CommandItem key={run.run_id} onSelect={() => go(`/runs/${run.run_id}`)}>
              <Gauge className="size-4" aria-hidden="true" />
              {run.task_name} — {run.run_id.slice(0, 8)}
            </CommandItem>
          ))}
        </CommandGroup>

        <CommandSeparator />

        <CommandGroup heading="Prompts">
          {promptsQuery.data?.slice(0, 5).map((prompt) => (
            <CommandItem key={prompt.version} onSelect={() => go(`/prompts/${prompt.version}`)}>
              <MessageSquareText className="size-4" aria-hidden="true" />
              {prompt.version} — {prompt.description}
            </CommandItem>
          ))}
        </CommandGroup>

        <CommandSeparator />

        <CommandGroup heading="Actions">
          <CommandItem onSelect={() => setTheme("light")}>
            <Sun className="size-4" aria-hidden="true" />
            Switch to light theme
          </CommandItem>
          <CommandItem onSelect={() => setTheme("dark")}>
            <Moon className="size-4" aria-hidden="true" />
            Switch to dark theme
          </CommandItem>
          <CommandItem
            onSelect={() => {
              onOpenChange(false);
              onShowShortcuts();
            }}
          >
            <Keyboard className="size-4" aria-hidden="true" />
            Keyboard shortcuts
          </CommandItem>
        </CommandGroup>
      </CommandList>
    </CommandDialog>
  );
}
