import { useEffect, useState } from "react";

interface HamalTopBarProps {
  onSignOut: () => void;
}

function formatLiveClock(now: Date): string {
  return now.toLocaleTimeString("he-IL", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hour12: false,
  });
}

function formatLiveDate(now: Date): string {
  const day = String(now.getDate()).padStart(2, "0");
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const year = String(now.getFullYear());
  return `${day}/${month}/${year}`;
}

function LiveClock({ clock, date }: { clock: string; date: string }) {
  return (
    <div className="flex flex-col items-center text-center">
      <span className="font-mono text-xl font-bold leading-none text-hamal-text">{clock}</span>
      <span className="mt-1 font-mono text-xs font-semibold text-hamal-muted">{date}</span>
    </div>
  );
}

export default function HamalTopBar({ onSignOut }: HamalTopBarProps) {
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const timer = window.setInterval(() => {
      setNow(new Date());
    }, 1000);
    return () => {
      window.clearInterval(timer);
    };
  }, []);

  const clock = formatLiveClock(now);
  const date = formatLiveDate(now);

  return (
    <header className="border-b border-hamal-border bg-hamal-panel px-5 py-3">
      <div className="flex items-center justify-between gap-3 sm:hidden">
        <div className="flex items-center gap-3">
          <span className="rounded-md bg-hamal-panelsoft px-3 py-1.5 text-lg font-extrabold tracking-wide text-hamal-text">
            ADVA
          </span>
          <h1 className="text-lg font-bold text-hamal-text">חמ"ל שיטפונות</h1>
        </div>
        <button
          type="button"
          onClick={onSignOut}
          className="rounded-md border border-hamal-border px-3 py-1.5 text-xs font-medium text-hamal-muted transition hover:bg-hamal-panelsoft"
        >
          יציאה
        </button>
      </div>
      <div className="mt-2 flex justify-center sm:hidden">
        <LiveClock clock={clock} date={date} />
      </div>

      <div className="hidden grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] items-center gap-3 sm:grid">
        <div className="flex items-center gap-3">
          <span className="rounded-md bg-hamal-panelsoft px-3 py-1.5 text-lg font-extrabold tracking-wide text-hamal-text">
            ADVA
          </span>
          <h1 className="text-lg font-bold text-hamal-text">חמ"ל שיטפונות</h1>
        </div>
        <LiveClock clock={clock} date={date} />
        <div className="flex justify-end">
          <button
            type="button"
            onClick={onSignOut}
            className="rounded-md border border-hamal-border px-3 py-1.5 text-xs font-medium text-hamal-muted transition hover:bg-hamal-panelsoft"
          >
            יציאה
          </button>
        </div>
      </div>
    </header>
  );
}
