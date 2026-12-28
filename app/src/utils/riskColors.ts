import type { RiskLevel } from "../data/snapshot";

// Maps a risk level to the solid chip colors used across the dashboard.
export const riskChipClass: Record<RiskLevel, string> = {
  low: "bg-hamal-low text-hamal-bg",
  mid: "bg-hamal-mid text-hamal-bg",
  high: "bg-hamal-high text-hamal-bg",
  danger: "bg-hamal-danger text-white",
};

// Maps a risk level to a stroke/fill hex for SVG map and graph edges.
export const riskHex: Record<RiskLevel, string> = {
  low: "#2fae60",
  mid: "#f5c518",
  high: "#f08c2e",
  danger: "#b12a4b",
};
