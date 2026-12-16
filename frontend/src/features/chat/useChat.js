import { useRef, useState } from "react";
import { askChat, maxQuestionLength } from "./chatApi.js";

export function useChat() {
  const [threads, setThreads] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [draft, setDraft] = useState("");
  const nextId = useRef(1);
  const pending = useRef(new Set());
  const authorization = useRef(null);
  const active = threads.find((thread) => thread.id === activeId);
  const latest = active?.turns.at(-1);
  const busy = latest?.status === "pending";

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
    setThreads((current) => [{ id, turns: [] }, ...current]);
    openThread(id);
  }

  async function request(id, turn, earlierTurns) {
    pending.current.add(id);
    const credentials = authorization.current;
    const history = earlierTurns
      .filter(({ status }) => status === "answered")
      .slice(-10)
      .map(({ question, answer }) => ({
        question,
        answer: Array.from(answer).slice(0, 4000).join(""),
      }));
    const result = await askChat(turn.question, history, credentials);
    if (
      result.status === "unauthorized" &&
      authorization.current === credentials
    ) {
      authorization.current = null;
    }
    pending.current.delete(id);
    setThreads((current) =>
      current.map((thread) =>
        thread.id === id
          ? {
              ...thread,
              turns: thread.turns.map((item) =>
                item.id === turn.id ? { ...turn, ...result } : item,
              ),
            }
          : thread,
      ),
    );
  }

  function send(text) {
    const question = text.trim();
    if (
      !question ||
      question.length > maxQuestionLength ||
      pending.current.has(activeId)
    )
      return;
    const turn = { id: nextId.current++, question, status: "pending" };
    const id = activeId ?? turn.id;
    const earlierTurns = active?.turns ?? [];
    const updated = { id, turns: [...earlierTurns, turn] };
    setThreads((current) => [
      updated,
      ...current.filter((thread) => thread.id !== id),
    ]);
    setActiveId(id);
    setDraft("");
    void request(id, turn, earlierTurns);
  }

  function retry(credentials) {
    if (!latest || pending.current.has(activeId)) return;
    if (credentials) authorization.current = credentials;
    const earlierTurns = active.turns.slice(0, -1);
    const turn = {
      id: latest.id,
      question: latest.question,
      status: "pending",
    };
    setThreads((current) =>
      current.map((thread) =>
        thread.id === activeId
          ? { ...thread, turns: [...earlierTurns, turn] }
          : thread,
      ),
    );
    void request(activeId, turn, earlierTurns);
  }

  return {
    threads,
    active,
    busy,
    draft,
    setDraft,
    openThread,
    startThread,
    send,
    retry,
  };
}
