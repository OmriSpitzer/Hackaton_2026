import { useState, type FormEvent } from "react";

import {
  chatFilterOptions,
  chatFooterLine,
  chatQuickPrompts,
  chatScopeLine,
  type ChatMessageData,
} from "../data/snapshot";
import ChatMessage from "./ChatMessage";

interface HamalChatProps {
  messages: ChatMessageData[];
  loading: boolean;
  onSend: (text: string) => void;
}

export default function HamalChat({ messages, loading, onSend }: HamalChatProps) {
  const [draft, setDraft] = useState("");
  const [filter, setFilter] = useState(chatFilterOptions[0]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = draft.trim();
    if (!text) {
      return;
    }
    onSend(text);
    setDraft("");
  }

  return (
    <section className="flex h-full flex-col rounded-xl border border-hamal-border bg-hamal-panel">
      <div className="border-b border-hamal-border px-4 py-3">
        <div className="flex items-center justify-between gap-2">
          <h2 className="text-sm font-bold text-hamal-text">צ'אט החמ"ל</h2>
          <span className="text-xs text-hamal-muted">{messages.length} התראות</span>
        </div>
        <label className="mt-2 flex items-center gap-2 text-xs text-hamal-muted">
          <span>המערכת שולחת לך:</span>
          <select
            value={filter}
            onChange={(event) => setFilter(event.target.value)}
            className="flex-1 rounded-md border border-hamal-border bg-hamal-bg px-2 py-1 text-hamal-text outline-none"
          >
            {chatFilterOptions.map((option) => (
              <option key={option} value={option}>
                {option}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="flex-1 space-y-2 overflow-y-auto px-4 py-3">
        {loading ? (
          <p className="text-xs text-hamal-muted">טוען הודעות...</p>
        ) : messages.length === 0 ? (
          <p className="text-xs text-hamal-muted">0 התראות</p>
        ) : (
          messages.map((message) => <ChatMessage key={message.id} message={message} />)
        )}
      </div>

      <div className="border-t border-hamal-border px-4 py-3">
        <p className="rounded-md bg-hamal-panelsoft px-3 py-2 text-[11px] text-hamal-muted">
          {chatScopeLine}
        </p>
        <div className="mt-2 flex flex-wrap gap-1.5">
          {chatQuickPrompts.map((prompt) => (
            <button
              key={prompt}
              type="button"
              onClick={() => setDraft(prompt)}
              className="rounded-full border border-hamal-border px-2.5 py-1 text-[11px] text-hamal-text transition hover:bg-hamal-panelsoft"
            >
              {prompt}
            </button>
          ))}
        </div>
        <form className="mt-2 flex gap-2" onSubmit={submit}>
          <input
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="כתוב לבוט, למשל: שלח"
            className="flex-1 rounded-md border border-hamal-border bg-hamal-bg px-3 py-2 text-sm text-hamal-text outline-none focus:border-hamal-mid"
          />
          <button
            type="submit"
            className="rounded-md bg-hamal-mid px-4 py-2 text-sm font-semibold text-hamal-bg transition hover:brightness-110"
          >
            השב
          </button>
        </form>
        <p className="mt-2 text-[10px] text-hamal-muted/70">{chatFooterLine}</p>
      </div>
    </section>
  );
}
