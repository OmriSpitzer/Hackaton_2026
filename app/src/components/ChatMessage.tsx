import { useState } from "react";

import type { ChatMessageData } from "../data/snapshot";
import { riskChipClass } from "../utils/riskColors";

export default function ChatMessage({ message }: { message: ChatMessageData }) {
  const [open, setOpen] = useState(false);
  const colored = Boolean(message.level);
  const surfaceClass = colored
    ? riskChipClass[message.level ?? "mid"]
    : "border border-hamal-border bg-hamal-panelsoft text-hamal-text";

  return (
    <button
      type="button"
      onClick={() => setOpen((value) => !value)}
      className={`w-full rounded-lg px-3 py-2 text-right ${surfaceClass}`}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className="truncate text-sm font-semibold">{message.author}</span>
            {message.tag ? (
              <span className="rounded-full bg-black/20 px-2 py-0.5 text-[10px] font-semibold">
                {message.tag}
              </span>
            ) : null}
          </div>
          {open ? (
            <p className="mt-1 whitespace-pre-wrap text-xs leading-relaxed opacity-90">{message.text}</p>
          ) : (
            <p className="mt-1 text-[11px] opacity-80">לחץ לפתיחת גוף ההתראה</p>
          )}
        </div>
        {typeof message.score === "number" ? (
          <span className="shrink-0 rounded-md bg-black/15 px-2 py-1 text-sm font-bold">
            {message.score.toFixed(1)}
          </span>
        ) : null}
      </div>
      <p className="mt-1 text-left text-[10px] opacity-70">{message.time}</p>
    </button>
  );
}
