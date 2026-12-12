import { useRef, useState } from "react";

export function useChat(findProducts) {
  const [threads, setThreads] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [draft, setDraft] = useState("");
  const nextId = useRef(1);
  const active = threads.find((thread) => thread.id === activeId);

  function openThread(id) {
    if (activeId !== id) setDraft("");
    setActiveId(id);
  }

  function startThread() {
    const unused = threads.find((thread) => !thread.turns.length);
    if (unused) {
      openThread(unused.id);
      return;
    }
    const id = nextId.current++;
    setThreads([{ id, turns: [] }, ...threads]);
    openThread(id);
  }

  function send(text) {
    const question = text.trim();
    if (!question) return;
    const turn = {
      id: nextId.current++,
      question,
      matches: findProducts(question),
    };
    const id = activeId ?? turn.id;
    const updated = { id, turns: [...(active?.turns ?? []), turn] };
    setThreads([updated, ...threads.filter((thread) => thread.id !== id)]);
    setActiveId(id);
    setDraft("");
  }

  return { threads, active, draft, setDraft, openThread, startThread, send };
}
