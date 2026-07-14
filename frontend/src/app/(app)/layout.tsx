"use client";

import { useState } from "react";

import { CommandPalette } from "@/components/design-system/command-palette";
import { DemoBanner } from "@/components/design-system/demo-banner";
import { KeyboardShortcutsDialog } from "@/components/design-system/keyboard-shortcuts-dialog";
import { PageTransition } from "@/components/design-system/page-transition";
import { AppSidebar, MobileSidebar } from "@/components/design-system/sidebar";
import { Topbar } from "@/components/design-system/topbar";
import { useKeyboardShortcut } from "@/hooks/use-keyboard-shortcut";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  const [commandPaletteOpen, setCommandPaletteOpen] = useState(false);
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const [shortcutsOpen, setShortcutsOpen] = useState(false);

  useKeyboardShortcut({
    key: "k",
    metaOrCtrl: true,
    onTrigger: () => setCommandPaletteOpen((open) => !open),
  });
  useKeyboardShortcut({
    key: "/",
    metaOrCtrl: true,
    onTrigger: () => setShortcutsOpen(true),
  });

  return (
    <div className="flex min-h-screen flex-col">
      <DemoBanner />
      <div className="flex flex-1">
        <AppSidebar />
        <MobileSidebar open={mobileSidebarOpen} onOpenChange={setMobileSidebarOpen} />
        <div className="flex min-w-0 flex-1 flex-col">
          <Topbar
            onOpenCommandPalette={() => setCommandPaletteOpen(true)}
            onOpenMobileSidebar={() => setMobileSidebarOpen(true)}
          />
          <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8">
            <div className="mx-auto w-full max-w-7xl">
              <PageTransition>{children}</PageTransition>
            </div>
          </main>
        </div>
      </div>

      <CommandPalette
        open={commandPaletteOpen}
        onOpenChange={setCommandPaletteOpen}
        onShowShortcuts={() => setShortcutsOpen(true)}
      />
      <KeyboardShortcutsDialog open={shortcutsOpen} onOpenChange={setShortcutsOpen} />
    </div>
  );
}
