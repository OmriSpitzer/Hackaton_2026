import { useState, type KeyboardEvent, type MouseEvent } from "react";

import { noSuggestedContacts, suggestedContactsTitle, type GraphNode } from "../data/snapshot";
import { riskChipClass } from "../utils/riskColors";

interface RiskNodeProps {
  node: GraphNode;
  expanded: boolean;
  reduced: boolean;
  onSelect: (nodeId: string) => void;
}

export default function RiskNode({ node, expanded, reduced, onSelect }: RiskNodeProps) {
  const [handled, setHandled] = useState(false);

  function toggleHandled(event: MouseEvent<HTMLButtonElement>) {
    event.stopPropagation();
    setHandled((value) => !value);
  }

  function selectFromKeyboard(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onSelect(node.id);
    }
  }

  const sizeClass = expanded
    ? "w-[196px] gap-2 px-3 py-3"
    : reduced
      ? "w-[72px] gap-0.5 px-1.5 py-1.5"
      : "w-[108px] gap-1 px-2 py-2.5";

  return (
    <div
      className={`absolute -translate-x-1/2 -translate-y-1/2 ${expanded ? "z-20" : "z-10"}`}
      style={{ left: `${node.x}%`, top: `${node.y}%` }}
    >
      <div
        role="button"
        tabIndex={0}
        onClick={() => onSelect(node.id)}
        onKeyDown={selectFromKeyboard}
        className={`flex cursor-pointer flex-col items-center rounded-lg text-center shadow-lg transition-all ${sizeClass} ${riskChipClass[node.level]}`}
      >
        <button
          type="button"
          aria-label="סמן כטופל"
          onClick={toggleHandled}
          className={`flex items-center justify-center rounded-sm border border-hamal-bg/60 bg-white/90 font-bold text-hamal-bg ${
            reduced ? "h-4 w-4 text-[10px]" : "h-5 w-5 text-xs"
          }`}
        >
          {handled ? "✓" : ""}
        </button>
        <span className={`font-bold leading-tight ${reduced ? "text-[10px]" : "text-xs"}`}>
          {node.label}
        </span>
        <span className={`font-extrabold leading-none ${reduced ? "text-xs" : "text-sm"}`}>
          {node.percent}%
        </span>
        {expanded ? (
          <div className="mt-1 w-full space-y-2 text-right" dir="rtl">
            <div>
              <p className="text-[11px] font-semibold">{suggestedContactsTitle}</p>
              {node.contacts.length === 0 ? (
                <p className="mt-1 text-[11px] opacity-80">{noSuggestedContacts}</p>
              ) : (
                <ul className="mt-1 space-y-1">
                  {node.contacts.map((contact) => (
                    <li key={contact.name} className="text-[11px]">
                      {contact.name}
                      {contact.role ? ` · ${contact.role}` : ""}
                      {contact.phone ? ` · ${contact.phone}` : ""}
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div>
              <p className="text-[11px] font-semibold">מה לעשות</p>
              {node.actions.length === 0 ? (
                <p className="mt-1 text-[11px] opacity-80">אין פעולות מוצעות</p>
              ) : (
                <ul className="mt-1 space-y-1">
                  {node.actions.map((action) => (
                    <li key={action} className="text-[11px]">
                      {action}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
}
