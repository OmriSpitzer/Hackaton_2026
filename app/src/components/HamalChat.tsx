import { useEffect, useRef, useState, type FormEvent } from "react";

import {
  chatFilterOptions,
  chatFooterLine,
  chatQuickPrompts,
  chatScopeEmpty,
  chatScopeLabel,
  chatScopeNoDecision,
  type ChatMessageData,
  type MapRegion,
} from "../data/snapshot";
import ChatMessage from "./ChatMessage";

interface HamalChatProps {
  messages: ChatMessageData[];
  loading: boolean;
  onSend: (text: string) => void;
  recipient: MapRegion | null;
  recipients: MapRegion[];
  onSelectRecipient: (regionId: string) => void;
}

export default function HamalChat({
  messages,
  loading,
  onSend,
  recipient,
  recipients,
  onSelectRecipient,
}: HamalChatProps) {
  const [draft, setDraft] = useState("");
  const [filter, setFilter] = useState(chatFilterOptions[0]);
  const [recipientOpen, setRecipientOpen] = useState(false);
  const recipientMenuRef = useRef<HTMLDivElement>(null);
  const recipientSelected = Boolean(recipient);

  useEffect(() => {
    if (!recipientOpen) {
      return;
    }

    function closeRecipientMenu(event: MouseEvent) {
      if (!recipientMenuRef.current?.contains(event.target as Node)) {
        setRecipientOpen(false);
      }
    }

    document.addEventListener("mousedown", closeRecipientMenu);
    return () => {
      document.removeEventListener("mousedown", closeRecipientMenu);
    };
  }, [recipientOpen]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = draft.trim();
    if (!text) {
      return;
    }
    onSend(text);
    setDraft("");
  }

  function toggleRecipientMenu() {
    setRecipientOpen((open) => !open);
  }

  function chooseRecipient(regionId: string) {
    onSelectRecipient(regionId);
    setRecipientOpen(false);
  }

  return (
    <section className="flex h-full min-h-0 flex-col rounded-xl border border-hamal-border bg-hamal-panel">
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
        <div className="relative" ref={recipientMenuRef}>
          <button
            type="button"
            aria-pressed={recipientSelected}
            aria-expanded={recipientOpen}
            aria-haspopup="listbox"
            onClick={toggleRecipientMenu}
            className={`flex w-full items-center justify-between gap-3 rounded-xl px-3 py-2.5 text-right transition ${
              recipientSelected
                ? "border border-hamal-border bg-[#3a4454] text-hamal-text"
                : "border border-hamal-border bg-hamal-panelsoft text-hamal-muted hover:border-hamal-muted/50 hover:text-hamal-text"
            }`}
          >
            <span className="min-w-0">
              <span className="block text-[10px] font-medium text-hamal-muted">
                {chatScopeLabel}
              </span>
              <span className="mt-0.5 block truncate text-sm font-semibold">
                {recipient ? recipient.name : chatScopeEmpty}
              </span>
            </span>
            <span className="flex shrink-0 items-center gap-2">
              {recipientSelected ? (
                <span className="rounded-full bg-black/20 px-2 py-0.5 text-[10px] font-semibold text-hamal-muted">
                  {chatScopeNoDecision}
                </span>
              ) : null}
              <span
                aria-hidden="true"
                className={`text-xs transition ${recipientOpen ? "rotate-180" : ""}`}
              >
                ▾
              </span>
            </span>
          </button>

          {recipientOpen ? (
            <ul
              role="listbox"
              aria-label={chatScopeLabel}
              className="absolute inset-x-0 bottom-full z-20 mb-1 max-h-48 overflow-y-auto rounded-xl border border-hamal-border bg-hamal-panel p-1 shadow-xl"
            >
              {recipients.map((region) => {
                const selected = recipient?.id === region.id;
                return (
                  <li key={region.id}>
                    <button
                      type="button"
                      role="option"
                      aria-selected={selected}
                      onClick={() => chooseRecipient(region.id)}
                      className={`flex w-full items-center justify-between rounded-lg px-3 py-2 text-right text-xs transition ${
                        selected
                          ? "bg-[#3a4454] font-semibold text-hamal-text"
                          : "text-hamal-text hover:bg-hamal-panelsoft"
                      }`}
                    >
                      <span>{region.name}</span>
                      {selected ? <span aria-hidden="true">✓</span> : null}
                    </button>
                  </li>
                );
              })}
            </ul>
          ) : null}
        </div>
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
