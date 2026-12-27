import { riskLegend } from "../data/snapshot";
import { riskChipClass } from "../utils/riskColors";

export default function RiskLegend() {
  return (
    <div className="flex flex-wrap items-stretch gap-px overflow-hidden rounded-lg border border-hamal-border">
      {riskLegend.map((entry) => (
        <div
          key={entry.label}
          className={`flex min-w-0 flex-1 flex-col items-center px-1.5 py-1 text-center ${riskChipClass[entry.level]}`}
        >
          <span className="whitespace-nowrap text-[10px] font-semibold leading-tight">{entry.label}</span>
          <span className="text-[11px] font-bold leading-tight">{entry.delta}</span>
        </div>
      ))}
    </div>
  );
}
