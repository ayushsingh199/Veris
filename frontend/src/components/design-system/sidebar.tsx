"use client";

import {
  Bell,
  Database,
  FileText,
  Gauge,
  GitCompareArrows,
  LayoutDashboard,
  type LucideIcon,
  MessageSquareText,
  Settings,
  Sparkles,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { Sheet, SheetContent, SheetTitle } from "@/components/ui/sheet";
import { NAV_ITEMS, type NavItem } from "@/lib/constants";
import { cn } from "@/lib/utils";

const ICONS: Record<NavItem["icon"], LucideIcon> = {
  dashboard: LayoutDashboard,
  runs: Gauge,
  regressions: GitCompareArrows,
  prompts: MessageSquareText,
  datasets: Database,
  reports: FileText,
  notifications: Bell,
  settings: Settings,
};

function BrandMark() {
  return (
    <Link href="/dashboard" className="flex items-center gap-2 px-2 py-1">
      <div className="flex size-7 items-center justify-center rounded-lg bg-gradient-brand text-brand-foreground">
        <Sparkles className="size-4" aria-hidden="true" />
      </div>
      <span className="text-sm font-semibold tracking-tight">Veris Studio</span>
    </Link>
  );
}

function NavLinks({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  return (
    <nav className="flex flex-1 flex-col gap-1 px-2" aria-label="Primary">
      {NAV_ITEMS.map((item) => {
        const Icon = ICONS[item.icon];
        const isActive = pathname === item.href || pathname?.startsWith(`${item.href}/`);
        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onNavigate}
            aria-current={isActive ? "page" : undefined}
            className={cn(
              "group relative flex items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-sm font-medium transition-colors",
              isActive
                ? "bg-brand-muted text-brand"
                : "text-muted-foreground hover:bg-muted hover:text-foreground",
            )}
          >
            <Icon className="size-4 shrink-0" aria-hidden="true" />
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}

/** The fixed desktop sidebar. Hidden below the `lg` breakpoint. */
export function AppSidebar() {
  return (
    <aside className="hidden w-56 shrink-0 flex-col border-r border-border py-4 lg:flex">
      <BrandMark />
      <div className="mt-6 flex flex-1 flex-col">
        <NavLinks />
      </div>
    </aside>
  );
}

interface MobileSidebarProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

/** The slide-over sidebar used on tablet/mobile, triggered from the topbar. */
export function MobileSidebar({ open, onOpenChange }: MobileSidebarProps) {
  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side="left" className="w-64 p-4">
        <SheetTitle className="sr-only">Navigation</SheetTitle>
        <BrandMark />
        <div className="mt-6 flex flex-1 flex-col">
          <NavLinks onNavigate={() => onOpenChange(false)} />
        </div>
      </SheetContent>
    </Sheet>
  );
}
