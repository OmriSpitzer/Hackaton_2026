import { useMemo, useState } from "react";

import type { RippleGraphAndDrop } from "../api";
import { graph, type GraphEdge, type GraphNode, type MapRegion, type RiskLevel } from "../data/snapshot";
import { riskChipClass, riskHex } from "../utils/riskColors";
import RiskNode from "./RiskNode";

interface CausalGraphProps {
  region: MapRegion | null;
  open: boolean;
  rippleData: RippleGraphAndDrop | null;
}

function riskLevelFromChance(chance: number): RiskLevel {
  if (chance >= 0.75) {
    return "danger";
  }
  if (chance >= 0.5) {
    return "high";
  }
  if (chance >= 0.25) {
    return "mid";
  }
  return "low";
}

function buildGraphFromRipple(rippleData: RippleGraphAndDrop): {
  title: string;
  subtitle: string;
  nodes: GraphNode[];
  edges: GraphEdge[];
  eventsCount: number;
  peopleAtRisk: number;
} {
  const alerts = rippleData.drop.slice(0, 8);
  const nodes: GraphNode[] = alerts.map((alert, index) => {
    const column = Math.max((alert.path?.length ?? 1) - 1, 0);
    const row = index % 4;
    return {
      id: alert.node_id,
      label: alert.name || alert.node_id,
      percent: Math.round((alert.ripple_chance || 0) * 100),
      level: riskLevelFromChance(alert.ripple_chance || 0),
      x: 88 - Math.min(column, 3) * 24,
      y: 16 + row * 22,
      column,
      contacts: [],
      actions: [],
    };
  });
  const visibleIds = new Set(nodes.map((node) => node.id));
  const edges: GraphEdge[] = [];
  for (const alert of alerts) {
    const path = alert.path || [];
    for (let index = 1; index < path.length; index += 1) {
      const from = path[index - 1];
      const to = path[index];
      if (visibleIds.has(from) && visibleIds.has(to)) {
        edges.push({ from, to });
      }
    }
  }
  const peopleAtRisk = Math.round(
    rippleData.drop.reduce((total, alert) => total + (alert.expected_lives || 0), 0),
  );
  const rain = rippleData.flood?.rain;
  const maxDepth = rippleData.drop.reduce((current, alert) => {
    const depth = alert.flood?.flood_depth_m;
    return typeof depth === "number" ? Math.max(current, depth) : current;
  }, 0);
  const subtitle =
    rain && typeof rain.rain_mm_per_hour === "number"
      ? `IMS ${rain.rain_mm_per_hour} מ"מ/שעה במשך ${rain.duration_hours ?? "?"} שעות. עומק הצפה מרבי ${maxDepth.toFixed(2)} מ'.`
      : graph.subtitle;
  return {
    title: rippleData.graph.title || graph.title,
    subtitle,
    nodes: nodes.length > 0 ? nodes : graph.nodes,
    edges: edges.length > 0 ? edges : graph.edges,
    eventsCount: rippleData.drop.length,
    peopleAtRisk,
  };
}

export default function CausalGraph({ region, open, rippleData }: CausalGraphProps) {
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const panelName = region?.name ?? "";
  const panelScore = region?.score ?? 0;
  const activeGraph = useMemo(
    () => (rippleData ? buildGraphFromRipple(rippleData) : graph),
    [rippleData],
  );
  const nodeById = useMemo(
    () => new Map(activeGraph.nodes.map((node) => [node.id, node])),
    [activeGraph.nodes],
  );
  const panelLevel = region?.level ?? graph.overallLevel;

  function selectNode(nodeId: string) {
    setSelectedNodeId((current) => (current === nodeId ? null : nodeId));
  }

  if (!open || !panelName) {
    return (
      <section className="flex h-full min-h-[520px] flex-col rounded-xl border border-hamal-border bg-hamal-panel p-4 lg:min-h-0">
        <h2 className="text-base font-bold text-hamal-text">לוח שיטפון</h2>
        <p className="mt-3 text-sm text-hamal-muted">לחץ על אזור במפה כדי לפתוח את לוח השיטפון</p>
      </section>
    );
  }

  return (
    <section className="flex h-full min-h-0 flex-col rounded-xl border border-hamal-border bg-hamal-panel p-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-bold text-hamal-text">{panelName}: מה עלול ליפול</h2>
          <p className="mt-1 text-xs text-hamal-muted">{activeGraph.subtitle}</p>
        </div>
        <span
          className={`shrink-0 rounded-md px-3 py-1.5 text-xl font-extrabold ${riskChipClass[panelLevel]}`}
        >
          {panelScore.toFixed(1)}
        </span>
      </div>

      <div className="relative mt-3 min-h-[420px] flex-1 overflow-visible" dir="ltr">
        <svg className="absolute inset-0 h-full w-full" preserveAspectRatio="none">
          {activeGraph.edges.map((edge) => {
            const from = nodeById.get(edge.from);
            const to = nodeById.get(edge.to);
            if (!from || !to) {
              return null;
            }
            return (
              <line
                key={`${edge.from}-${edge.to}`}
                x1={`${from.x}%`}
                y1={`${from.y}%`}
                x2={`${to.x}%`}
                y2={`${to.y}%`}
                stroke={riskHex[from.level]}
                strokeWidth={5}
                strokeOpacity={0.85}
              />
            );
          })}
        </svg>
        {activeGraph.nodes.map((node) => (
          <RiskNode
            key={node.id}
            node={node}
            expanded={selectedNodeId === node.id}
            reduced={selectedNodeId !== null && selectedNodeId !== node.id}
            onSelect={selectNode}
          />
        ))}
      </div>

      <div className="mt-3 grid grid-cols-2 gap-3">
        <div className="rounded-lg border border-hamal-border bg-hamal-panelsoft px-4 py-3 text-center">
          <p className="text-xs text-hamal-muted">אירועים לגובי החירום</p>
          <p className="text-2xl font-extrabold text-hamal-text">{activeGraph.eventsCount}</p>
        </div>
        <div className="rounded-lg border border-hamal-border bg-hamal-panelsoft px-4 py-3 text-center">
          <p className="text-xs text-hamal-muted">בני אדם בסכנה (תוחלת)</p>
          <p className="text-2xl font-extrabold text-hamal-text">{activeGraph.peopleAtRisk}</p>
        </div>
      </div>

      <div className="mt-3 rounded-lg border border-hamal-border bg-hamal-panelsoft px-4 py-2">
        <p className="text-sm font-semibold text-hamal-text">{graph.responseLine}</p>
        <p className="mt-1 text-xs text-hamal-muted">{graph.responseHint}</p>
      </div>
    </section>
  );
}
