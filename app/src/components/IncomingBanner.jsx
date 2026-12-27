import { useUi } from "../contexts/UiContext.jsx";

export default function IncomingBanner() {
  const { incomingNotification } = useUi();

  if (!incomingNotification) {
    return null;
  }

  return (
    <div className="border-b border-amber-300 bg-amber-100 px-6 py-3 text-amber-950">
      <p className="text-sm font-semibold">New flood notification</p>
      <p className="text-sm">
        {incomingNotification.title}
        {incomingNotification.area ? ` · ${incomingNotification.area}` : ""}
      </p>
    </div>
  );
}
