import { useEffect, useState } from "react";

import { createNotification, listNotifications } from "../api.js";
import IncomingBanner from "../components/IncomingBanner.jsx";
import NotificationForm from "../components/NotificationForm.jsx";
import NotificationInbox from "../components/NotificationInbox.jsx";
import { useError } from "../contexts/ErrorContext.jsx";
import { useLoad } from "../contexts/LoadContext.jsx";
import { useUi } from "../contexts/UiContext.jsx";
import { useUser } from "../contexts/UserContext.jsx";

function normalizeNotifications(payload) {
  if (Array.isArray(payload)) {
    return payload;
  }
  if (Array.isArray(payload?.notifications)) {
    return payload.notifications;
  }
  return [];
}

export default function Workspace() {
  const { user, signOut } = useUser();
  const { error, setError, clearError } = useError();
  const { startLoading, stopLoading } = useLoad();
  const { showIncomingNotification, clearIncomingNotification } = useUi();
  const [notifications, setNotifications] = useState([]);

  async function loadNotifications() {
    startLoading("notifications");
    try {
      const payload = await listNotifications();
      setNotifications(normalizeNotifications(payload));
      clearError();
    } catch {
      setNotifications([]);
      setError("Inbox could not load notifications from adva_server.");
    } finally {
      stopLoading("notifications");
    }
  }

  useEffect(() => {
    loadNotifications();
  }, []);

  async function submitNotification(notification) {
    startLoading("submitNotification");
    clearError();
    try {
      const payload = await createNotification({
        ...notification,
        submitted_by: user.username,
      });
      showIncomingNotification({
        ...notification,
        id: payload?.id,
        created_at: new Date().toISOString(),
      });
      await loadNotifications();
      return true;
    } catch {
      setError("adva_server did not accept the notification.");
      return false;
    } finally {
      stopLoading("submitNotification");
    }
  }

  function signOutOfficial() {
    clearIncomingNotification();
    signOut();
  }

  return (
    <div className="min-h-screen">
      <header className="flex items-center justify-between bg-slate-900 px-6 py-4 text-white">
        <div>
          <p className="text-lg font-semibold">Adva</p>
          <p className="text-sm text-slate-300">{user.username}</p>
        </div>
        <button
          className="rounded-lg border border-slate-500 px-3 py-1.5 text-sm hover:bg-slate-800"
          type="button"
          onClick={signOutOfficial}
        >
          Sign out
        </button>
      </header>

      <IncomingBanner />

      <main className="mx-auto grid max-w-6xl gap-6 px-6 py-6 lg:grid-cols-2">
        <NotificationForm onSubmit={submitNotification} />
        <NotificationInbox notifications={notifications} />
      </main>

      {error ? (
        <p className="mx-auto max-w-6xl px-6 pb-6 text-sm text-red-700">{error}</p>
      ) : null}
    </div>
  );
}
