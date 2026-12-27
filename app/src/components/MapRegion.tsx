import type { MapRegion as MapRegionData } from "../data/snapshot";
import { riskChipClass } from "../utils/riskColors";

interface MapRegionProps {
  region: MapRegionData;
  score: number;
  selected: boolean;
  onSelect: (regionId: string) => void;
}

export default function MapRegion({ region, score, selected, onSelect }: MapRegionProps) {
  return (
    <button
      type="button"
      onClick={() => onSelect(region.id)}
      className={`absolute flex -translate-x-1/2 -translate-y-1/2 flex-col items-center ${
        selected ? "z-10 scale-110" : ""
      }`}
      style={{ left: `${region.x}%`, top: `${region.y}%` }}
    >
      <span className={`rounded-md px-2 py-0.5 text-sm font-extrabold shadow ${riskChipClass[region.level]}`}>
        {score.toFixed(1)}
      </span>
      <span className="mt-0.5 whitespace-nowrap text-[11px] font-semibold text-hamal-text">
        {region.name}
      </span>
    </button>
  );
}
