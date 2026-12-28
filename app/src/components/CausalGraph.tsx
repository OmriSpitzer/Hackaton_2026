import { useState } from "react";

import { graph, type MapRegion } from "../data/snapshot";
import { riskChipClass, riskHex } from "../utils/riskColors";
import RiskNode from "./RiskNode";

const nodeById = new Map(graph.nodes.map((node) => [node.id, node]));

interface CausalGraphProps {
  notificationCount: number;
  region: MapRegion | null;
  open: boolean;
  focusName?: string;
  focusLevel?: MapRegion["level"];
  focusScore?: number;
}

export default function CausalGraph({
  notificationCount,
  region,
  open,
  focusName,
  focusLevel,
  focusScore,
}: CausalGraphProps) {
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const hasNotifications = notificationCount > 0;
  const eventsCount = hasNotifications ? graph.eventsCount : 0;
  const peopleAtRisk = hasNotifications ? graph.peopleAtRisk : 0;
  const panelName = region?.name ?? focusName ?? "";
  const panelScore = region
    ? hasNotifications
      ? region.score
      : 0
    : (focusScore ?? 0);
  const panelLevel = region?.level ?? focusLevel ?? graph.overallLevel;

  function selectNode(nodeId: string) {
    setSelectedNodeId((current) => (current === nodeId ? null : nodeId));
  }

  if (!open || !panelName) {
    return (
      <section className="flex h-full min-h-[520px] flex-col rounded-xl border border-hamal-border bg-hamal-panel p-4 lg:min-h-0">
        <h2 className="text-base font-bold text-hamal-text">לוח שיטפון</h2>
        <p className="mt-3 text-sm text-hamal-muted">לחץ על אזור במפה או על התראה כדי לפתוח את לוח השיטפון</p>
      </section>
    );
  }

  return (
    <section className="flex h-full min-h-0 flex-col rounded-xl border border-hamal-border bg-hamal-panel p-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-bold text-hamal-text">{panelName}: מה עלול ליפול</h2>
          <p className="mt-1 text-xs text-hamal-muted">{graph.subtitle}</p>
        </div>
        <span
          className={`shrink-0 rounded-md px-3 py-1.5 text-xl font-extrabold ${riskChipClass[panelLevel]}`}
        >
          {panelScore.toFixed(1)}
        </span>
      </div>

      <div className="relative mt-3 min-h-[420px] flex-1 overflow-visible" dir="ltr">
        <svg className="absolute inset-0 h-full w-full" preserveAspectRatio="none">
          {graph.edges.map((edge) => {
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
        {graph.nodes.map((node) => (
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
          <p className="text-2xl font-extrabold text-hamal-text">{eventsCount}</p>
        </div>
        <div className="rounded-lg border border-hamal-border bg-hamal-panelsoft px-4 py-3 text-center">
          <p className="text-xs text-hamal-muted">בני אדם בסכנה (תוחלת)</p>
          <p className="text-2xl font-extrabold text-hamal-text">{peopleAtRisk}</p>
        </div>
      </div>

      <div className="mt-3 rounded-lg border border-hamal-border bg-hamal-panelsoft px-4 py-2">
        <p className="text-sm font-semibold text-hamal-text">{graph.responseLine}</p>
        <p className="mt-1 text-xs text-hamal-muted">{graph.responseHint}</p>
      </div>
    </section>
  );
}
