import { useEffect } from "react";

interface ShortcutOptions {
  key: string;
  metaOrCtrl?: boolean;
  onTrigger: () => void;
  enabled?: boolean;
}

/** Registers a global keyboard shortcut (e.g. Cmd/Ctrl+K) for the component's lifetime. */
export function useKeyboardShortcut({
  key,
  metaOrCtrl = false,
  onTrigger,
  enabled = true,
}: ShortcutOptions) {
  useEffect(() => {
    if (!enabled) return;
    function handler(event: KeyboardEvent) {
      const matchesModifier = metaOrCtrl ? event.metaKey || event.ctrlKey : true;
      if (matchesModifier && event.key.toLowerCase() === key.toLowerCase()) {
        event.preventDefault();
        onTrigger();
      }
    }
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [key, metaOrCtrl, onTrigger, enabled]);
}
