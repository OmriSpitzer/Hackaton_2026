import { lazy, Suspense, useEffect, useRef, useState } from "react";

import { createNotification, listNotifications, type NotificationItem } from "../api";
import HamalChat from "../components/HamalChat";
import HamalTopBar from "../components/HamalTopBar";
import PanelFallback from "../components/PanelFallback";
import { useLoad } from "../contexts/LoadContext";
import { useUser } from "../contexts/UserContext";
import {
  fallbackAlerts,
  mapRegions,
  type AlertItem,
  type ChatMessageData,
  type RiskLevel,
} from "../data/snapshot";
import {
  captureDeviceLocation,
  regionIdForLocation,
  regionIdFromStoredLocation,
} from "../utils/deviceLocation";

const CausalGraph = lazy(() => import("../components/CausalGraph"));
const FloodMap = lazy(() => import("../components/FloodMap"));

const severityLevel: Record<string, RiskLevel> = {
  Low: "low",
  Medium: "mid",
  High: "high",
  Critical: "danger",
};

const severityRank: Record<RiskLevel, number> = {
  danger: 0,
  high: 1,
  mid: 2,
  low: 3,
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

function toAlertItem(item: NotificationItem, index: number): AlertItem {
  const level = item.severity ? severityLevel[item.severity] ?? "mid" : "mid";
  return {
    id: item.id ?? `note-${index}`,
    area: item.area ?? item.submitted_by ?? "מערכת",
    title: item.title ?? item.message ?? "התראה",
    message: item.message ?? item.title ?? "",
    time: formatTime(item.created_at),
    severity: item.severity ?? "Medium",
    level,
  };
}

function sortAlertsBySeverity(items: AlertItem[]): AlertItem[] {
  return [...items].sort((left, right) => {
    const rankDelta = severityRank[left.level] - severityRank[right.level];
    if (rankDelta !== 0) {
      return rankDelta;
    }
    return right.time.localeCompare(left.time);
  });
}

function regionIdForAlertArea(area: string): string | null {
  const exact = mapRegions.find((region) => region.name === area);
  if (exact) {
    return exact.id;
  }
  const partial = mapRegions.find(
    (region) => area.includes(region.name) || region.name.includes(area),
  );
  return partial?.id ?? null;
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
  const { user } = useUser();
  const { startLoading, stopLoading, isLoading } = useLoad();
  const [messages, setMessages] = useState<ChatMessageData[]>([]);
  const [alerts, setAlerts] = useState<AlertItem[]>([]);
  const [selectedRegionId, setSelectedRegionId] = useState<string | null>(regionIdFromStoredLocation);
  const [selectedAlertId, setSelectedAlertId] = useState<string | null>(null);
  const [recipientRegionId, setRecipientRegionId] = useState<string | null>(null);
  const userPickedRegion = useRef(false);
  const loadingChat = isLoading("chat");
  const notificationCount = alerts.length;
  const selectedRegion = mapRegions.find((region) => region.id === selectedRegionId) ?? null;
  const selectedAlert = alerts.find((alert) => alert.id === selectedAlertId) ?? null;
  const recipientRegion = mapRegions.find((region) => region.id === recipientRegionId) ?? null;
  const graphOpen = Boolean(selectedRegion || selectedAlert);

  function selectRegion(regionId: string) {
    userPickedRegion.current = true;
    setSelectedRegionId((current) => (current === regionId ? null : regionId));
  }

  function chooseRecipient(regionId: string) {
    setRecipientRegionId(regionId);
  }

  function selectAlert(alertId: string) {
    const alert = alerts.find((item) => item.id === alertId);
    if (!alert) {
      return;
    }
    setSelectedAlertId(alertId);
    const regionId = regionIdForAlertArea(alert.area);
    if (regionId) {
      userPickedRegion.current = true;
      setSelectedRegionId(regionId);
    }
  }

  useEffect(() => {
    let active = true;

    async function selectAreaFromDevice() {
      const location = await captureDeviceLocation();
      if (!active || !location || userPickedRegion.current) {
        return;
      }
      setSelectedRegionId(regionIdForLocation(location.lat, location.lng));
    }

    selectAreaFromDevice();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;
    async function loadChat() {
      startLoading("chat");
      try {
        const payload = await listNotifications();
        const items = normalizeNotifications(payload);
        if (active) {
          setMessages(items.map(toChatMessage));
          setAlerts(
            items.length > 0 ? sortAlertsBySeverity(items.map(toAlertItem)) : sortAlertsBySeverity(fallbackAlerts),
          );
        }
      } catch {
        if (active) {
          setMessages([]);
          setAlerts(sortAlertsBySeverity(fallbackAlerts));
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
    setAlerts((current) =>
      sortAlertsBySeverity([
        {
          id: localMessage.id,
          area: recipientRegion?.name ?? user?.username ?? 'חמ"ל',
          title: text,
          message: text,
          time: localMessage.time,
          severity: "Medium",
          level: "mid",
        },
        ...current,
      ]),
    );
    // Best-effort submit to adva_server; the chat still updates locally.
    createNotification({
      message: text,
      area: recipientRegion?.name,
      submitted_by: user?.username,
    }).catch(() => undefined);
  }

  return (
    <div className="flex min-h-screen flex-col bg-hamal-bg font-hebrew text-hamal-text lg:h-screen lg:overflow-hidden">
      <HamalTopBar />

      <main className="flex flex-1 flex-col gap-3 overflow-y-auto p-3 lg:overflow-hidden">
        <div className="flex min-h-0 flex-1 flex-col gap-3 lg:flex-row">
          <div className="min-h-0 lg:h-full lg:w-[42rem]">
            <Suspense fallback={<PanelFallback label="טוען מפה..." />}>
              <FloodMap
                notificationCount={notificationCount}
                selectedId={selectedRegionId}
                onSelect={selectRegion}
                alerts={alerts}
                alertsLoading={loadingChat}
                selectedAlertId={selectedAlertId}
                onSelectAlert={selectAlert}
              />
            </Suspense>
          </div>

          <div className="min-h-0 flex-1 lg:h-full">
            <Suspense fallback={<PanelFallback label="טוען גרף..." />}>
              <CausalGraph
                notificationCount={notificationCount}
                region={selectedRegion}
                open={graphOpen}
                focusName={selectedAlert?.area}
                focusLevel={selectedAlert?.level}
                focusScore={selectedAlert?.score}
              />
            </Suspense>
          </div>

          <div className="min-h-0 lg:h-full lg:w-96">
            <HamalChat
              messages={messages}
              loading={loadingChat}
              onSend={sendChatMessage}
              recipient={recipientRegion}
              recipients={mapRegions}
              onSelectRecipient={chooseRecipient}
            />
          </div>
        </div>
      </main>
    </div>
  );
}
