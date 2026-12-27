import { lazy, Suspense, useEffect, useState } from "react";

import { createNotification, listNotifications, type NotificationItem } from "../api";
import HamalChat from "../components/HamalChat";
import HamalTopBar from "../components/HamalTopBar";
import PanelFallback from "../components/PanelFallback";
import { useLoad } from "../contexts/LoadContext";
import { useUser } from "../contexts/UserContext";
import { type ChatMessageData, type RiskLevel } from "../data/snapshot";

const CausalGraph = lazy(() => import("../components/CausalGraph"));
const FloodMap = lazy(() => import("../components/FloodMap"));

const severityLevel: Record<string, RiskLevel> = {
  Low: "low",
  Medium: "mid",
  High: "high",
  Critical: "danger",
};

function formatTime(iso?: string): string {
  if (!iso) {
    return "";
  }
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) {
    return "";
  }
  return parsed.toLocaleTimeString("he-IL", { hour: "2-digit", minute: "2-digit" });
}

function toChatMessage(item: NotificationItem, index: number): ChatMessageData {
  return {
    id: item.id ?? `note-${index}`,
    author: item.submitted_by ?? item.area ?? "מערכת",
    text: item.message ?? item.title ?? "",
    time: formatTime(item.created_at),
    level: item.severity ? severityLevel[item.severity] ?? "mid" : "mid",
  };
}

function normalizeNotifications(
  payload: NotificationItem[] | { notifications?: NotificationItem[] } | null,
): NotificationItem[] {
  if (Array.isArray(payload)) {
    return payload;
  }
  if (payload && Array.isArray(payload.notifications)) {
    return payload.notifications;
  }
  return [];
}

export default function HamalDashboard() {
  const { user, signOut } = useUser();
  const { startLoading, stopLoading, isLoading } = useLoad();
  const [messages, setMessages] = useState<ChatMessageData[]>([]);
  const loadingChat = isLoading("chat");
  const notificationCount = messages.length;

  useEffect(() => {
    let active = true;
    async function loadChat() {
      startLoading("chat");
      try {
        const payload = await listNotifications();
        const items = normalizeNotifications(payload);
        if (active) {
          setMessages(items.map(toChatMessage));
        }
      } catch {
        if (active) {
          setMessages([]);
        }
      } finally {
        if (active) {
          stopLoading("chat");
        }
      }
    }
    loadChat();
    return () => {
      active = false;
    };
  }, [startLoading, stopLoading]);

  function sendChatMessage(text: string) {
    const localMessage: ChatMessageData = {
      id: `local-${Date.now()}`,
      author: user?.username ?? "חמ\"ל",
      text,
      time: formatTime(new Date().toISOString()),
      level: "mid",
    };
    setMessages((current) => [...current, localMessage]);
    // Best-effort submit to adva_server; the chat still updates locally.
    createNotification({ message: text, area: "ערבה תיכונה", submitted_by: user?.username }).catch(
      () => undefined,
    );
  }

  return (
    <div className="flex min-h-screen flex-col bg-hamal-bg font-hebrew text-hamal-text">
      <HamalTopBar onSignOut={signOut} />

      <main className="flex flex-1 flex-col gap-3 overflow-hidden p-3">
        <div className="flex min-h-0 flex-1 flex-col gap-3 lg:flex-row">
          <div className="lg:w-[26rem]">
            <Suspense fallback={<PanelFallback label="טוען מפה..." />}>
              <FloodMap notificationCount={notificationCount} />
            </Suspense>
          </div>

          <div className="min-h-0 flex-1">
            <Suspense fallback={<PanelFallback label="טוען גרף..." />}>
              <CausalGraph notificationCount={notificationCount} />
            </Suspense>
          </div>

          <div className="lg:w-96">
            <HamalChat messages={messages} loading={loadingChat} onSend={sendChatMessage} />
          </div>
        </div>
      </main>
    </div>
  );
}
