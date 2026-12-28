import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

interface ErrorContextValue {
  error: string;
  setError: (nextError: string) => void;
  clearError: () => void;
}

const ErrorContext = createContext<ErrorContextValue | null>(null);

export function ErrorProvider({ children }: { children: ReactNode }) {
  const [error, setErrorState] = useState("");

  const setError = useCallback((nextError: string) => {
    setErrorState(nextError || "");
  }, []);

  const clearError = useCallback(() => {
    setErrorState("");
  }, []);

  const value = useMemo(
    () => ({
      error,
      setError,
      clearError,
    }),
    [error, setError, clearError],
  );

  return <ErrorContext.Provider value={value}>{children}</ErrorContext.Provider>;
}

export function useError() {
  const context = useContext(ErrorContext);
  if (!context) {
    throw new Error("useError must be used within ErrorProvider");
  }
  return context;
}
