import { createContext, useCallback, useContext, useMemo, useState } from "react";

const ErrorContext = createContext(null);

export function ErrorProvider({ children }) {
  const [error, setErrorState] = useState("");

  const setError = useCallback((nextError) => {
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
