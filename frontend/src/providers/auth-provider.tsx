"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";

import { API_KEY_STORAGE_KEY } from "@/lib/constants";

interface AuthContextValue {
  /** The persisted API key, or null if none is set (auth_mode="none" deployments never need one). */
  apiKey: string | null;
  /** True once localStorage has been read on the client (avoids a hydration flash). */
  isReady: boolean;
  setApiKey: (key: string | null) => void;
  clearApiKey: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [apiKey, setApiKeyState] = useState<string | null>(null);
  const [isReady, setIsReady] = useState(false);

  useEffect(() => {
    setApiKeyState(window.localStorage.getItem(API_KEY_STORAGE_KEY));
    setIsReady(true);
  }, []);

  const setApiKey = useCallback((key: string | null) => {
    setApiKeyState(key);
    if (key) {
      window.localStorage.setItem(API_KEY_STORAGE_KEY, key);
    } else {
      window.localStorage.removeItem(API_KEY_STORAGE_KEY);
    }
  }, []);

  const clearApiKey = useCallback(() => setApiKey(null), [setApiKey]);

  const value = useMemo(
    () => ({ apiKey, isReady, setApiKey, clearApiKey }),
    [apiKey, isReady, setApiKey, clearApiKey],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
