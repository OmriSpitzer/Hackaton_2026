import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

interface LoadContextValue {
  startLoading: (key: string) => void;
  stopLoading: (key: string) => void;
  isLoading: (key: string) => boolean;
}

const LoadContext = createContext<LoadContextValue | null>(null);

export function LoadProvider({ children }: { children: ReactNode }) {
  const [loadingKeys, setLoadingKeys] = useState<Record<string, boolean>>({});

  const startLoading = useCallback((key: string) => {
    setLoadingKeys((current) => ({ ...current, [key]: true }));
  }, []);

  const stopLoading = useCallback((key: string) => {
    setLoadingKeys((current) => {
      const next = { ...current };
      delete next[key];
      return next;
    });
  }, []);

  const isLoading = useCallback((key: string) => Boolean(loadingKeys[key]), [loadingKeys]);

  const value = useMemo(
    () => ({
      startLoading,
      stopLoading,
      isLoading,
    }),
    [startLoading, stopLoading, isLoading],
  );

  return <LoadContext.Provider value={value}>{children}</LoadContext.Provider>;
}

export function useLoad() {
  const context = useContext(LoadContext);
  if (!context) {
    throw new Error("useLoad must be used within LoadProvider");
  }
  return context;
}
