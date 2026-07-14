"use client";

import { KeyRound, Menu, Search } from "lucide-react";

import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/design-system/theme-toggle";
import { useAuth } from "@/providers/auth-provider";
import { cn } from "@/lib/utils";

interface TopbarProps {
  onOpenCommandPalette: () => void;
  onOpenMobileSidebar: () => void;
}

/** The sticky top bar: mobile menu trigger, global search launcher, theme, auth status. */
export function Topbar({ onOpenCommandPalette, onOpenMobileSidebar }: TopbarProps) {
  const { apiKey, isReady } = useAuth();

  return (
    <header className="sticky top-0 z-30 flex h-14 shrink-0 items-center gap-3 border-b border-border bg-background/80 px-4 backdrop-blur-md">
      <Button
        variant="ghost"
        size="icon"
        className="lg:hidden"
        onClick={onOpenMobileSidebar}
        aria-label="Open navigation"
      >
        <Menu className="size-5" />
      </Button>

      <button
        type="button"
        onClick={onOpenCommandPalette}
        className="flex flex-1 max-w-sm items-center gap-2 rounded-lg border border-border bg-muted/50 px-3 py-1.5 text-sm text-muted-foreground transition-colors hover:border-ring hover:text-foreground"
      >
        <Search className="size-4" aria-hidden="true" />
        <span className="flex-1 text-left">Search or jump to…</span>
        <kbd className="rounded border border-border bg-background px-1.5 py-0.5 font-mono text-[10px]">
          ⌘K
        </kbd>
      </button>

      <div className="ml-auto flex items-center gap-2">
        <span
          className={cn(
            "hidden items-center gap-1.5 rounded-full border px-2 py-0.5 text-xs font-medium sm:flex",
            isReady && apiKey
              ? "border-emerald-500/20 bg-emerald-500/10 text-emerald-600 dark:text-emerald-400"
              : "border-border bg-muted text-muted-foreground",
          )}
        >
          <KeyRound className="size-3" aria-hidden="true" />
          {isReady && apiKey ? "API key set" : "No auth"}
        </span>
        <ThemeToggle />
      </div>
    </header>
  );
}
