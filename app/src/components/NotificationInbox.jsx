function formatNotificationTime(value) {
  if (!value) {
    return "";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export default function NotificationInbox({ notifications }) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-slate-900">Inbox</h2>
      <p className="mt-1 text-sm text-slate-600">Notifications for this official body.</p>

      {notifications.length === 0 ? (
        <p className="mt-6 rounded-lg border border-dashed border-slate-300 px-4 py-8 text-center text-sm text-slate-500">
          No notifications yet.
        </p>
      ) : (
        <ul className="mt-6 space-y-3">
          {notifications.map((notification) => (
            <li
              key={notification.id || `${notification.title}-${notification.created_at}`}
              className="rounded-xl border border-slate-200 px-4 py-3"
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="font-medium text-slate-900">{notification.title}</p>
                  <p className="mt-1 text-sm text-slate-600">
                    {notification.area}
                    {notification.severity ? ` · ${notification.severity}` : ""}
                  </p>
                  {notification.message ? (
                    <p className="mt-2 text-sm text-slate-700">{notification.message}</p>
                  ) : null}
                </div>
                <span className="shrink-0 text-xs text-slate-500">
                  {formatNotificationTime(notification.created_at)}
                </span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
