import { createContext, useCallback, useContext, useMemo, useState } from "react";

const UiContext = createContext(null);

export function UiProvider({ children }) {
  const [incomingNotification, setIncomingNotification] = useState(null);

  const showIncomingNotification = useCallback((notification) => {
    setIncomingNotification(notification);
  }, []);

  const clearIncomingNotification = useCallback(() => {
    setIncomingNotification(null);
  }, []);

  const value = useMemo(
    () => ({
      incomingNotification,
      showIncomingNotification,
      clearIncomingNotification,
    }),
    [incomingNotification, showIncomingNotification, clearIncomingNotification],
  );

  return <UiContext.Provider value={value}>{children}</UiContext.Provider>;
}

export function useUi() {
  const context = useContext(UiContext);
  if (!context) {
    throw new Error("useUi must be used within UiProvider");
  }
  return context;
}
