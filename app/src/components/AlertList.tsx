import {
  alertSeverityLabel,
  alertSeverityOrder,
  type AlertItem,
  type RiskLevel,
} from "../data/snapshot";
import { riskChipClass } from "../utils/riskColors";

interface AlertListProps {
  alerts: AlertItem[];
  loading: boolean;
  selectedId: string | null;
  onSelect: (alertId: string) => void;
}

function alertsForLevel(alerts: AlertItem[], level: RiskLevel): AlertItem[] {
  return alerts.filter((alert) => alert.level === level);
}

export default function AlertList({ alerts, loading, selectedId, onSelect }: AlertListProps) {
  return (
    <aside className="flex h-full max-h-[28rem] min-h-0 w-52 shrink-0 flex-col overflow-hidden rounded-lg border border-hamal-border bg-hamal-panelsoft lg:max-h-none">
      <div className="border-b border-hamal-border px-3 py-2">
        <h3 className="text-xs font-bold text-hamal-text">התראות</h3>
        <p className="text-[10px] text-hamal-muted">{alerts.length} לפי חומרה</p>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto px-2 py-2">
        {loading ? (
          <p className="px-1 text-[11px] text-hamal-muted">טוען התראות...</p>
        ) : alerts.length === 0 ? (
          <p className="px-1 text-[11px] text-hamal-muted">0 התראות</p>
        ) : (
          <div className="space-y-3">
            {alertSeverityOrder.map((level) => {
              const group = alertsForLevel(alerts, level);
              if (group.length === 0) {
                return null;
              }
              return (
                <section key={level}>
                  <p className="mb-1 px-1 text-[10px] font-semibold text-hamal-muted">
                    {alertSeverityLabel[level]} · {group.length}
                  </p>
                  <ul className="space-y-1.5">
                    {group.map((alert) => {
                      const selected = alert.id === selectedId;
                      return (
                        <li key={alert.id}>
                          <button
                            type="button"
                            aria-pressed={selected}
                            onClick={() => onSelect(alert.id)}
                            className={`w-full rounded-lg px-2.5 py-2 text-right transition ${riskChipClass[alert.level]} ${
                              selected ? "ring-2 ring-hamal-text" : "opacity-90 hover:opacity-100"
                            }`}
                          >
                            <div className="flex items-start justify-between gap-2">
                              <span className="min-w-0 truncate text-xs font-bold">{alert.area}</span>
                              {typeof alert.score === "number" ? (
                                <span className="shrink-0 text-xs font-extrabold">
                                  {alert.score.toFixed(1)}
                                </span>
                              ) : null}
                            </div>
                            <p className="mt-0.5 line-clamp-2 text-[11px] leading-snug opacity-90">
                              {alert.title}
                            </p>
                            <p className="mt-1 text-left text-[10px] opacity-70">{alert.time}</p>
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                </section>
              );
            })}
          </div>
        )}
      </div>
    </aside>
  );
}
