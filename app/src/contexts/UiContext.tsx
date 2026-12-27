import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import type { NotificationItem } from "../api";

interface UiContextValue {
  incomingNotification: NotificationItem | null;
  showIncomingNotification: (notification: NotificationItem) => void;
  clearIncomingNotification: () => void;
}

const UiContext = createContext<UiContextValue | null>(null);

export function UiProvider({ children }: { children: ReactNode }) {
  const [incomingNotification, setIncomingNotification] = useState<NotificationItem | null>(null);

  const showIncomingNotification = useCallback((notification: NotificationItem) => {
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
