import { createContext, useCallback, useContext, useMemo, useState } from "react";

const LoadContext = createContext(null);

export function LoadProvider({ children }) {
  const [loadingKeys, setLoadingKeys] = useState({});

  const startLoading = useCallback((key) => {
    setLoadingKeys((current) => ({ ...current, [key]: true }));
  }, []);

  const stopLoading = useCallback((key) => {
    setLoadingKeys((current) => {
      const next = { ...current };
      delete next[key];
      return next;
    });
  }, []);

  const isLoading = useCallback((key) => Boolean(loadingKeys[key]), [loadingKeys]);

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
