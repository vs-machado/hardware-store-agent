import { ArrowUp } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

import { maxQuestionLength } from "./chatApi.js";

export function ChatComposer({
  inputRef,
  draft,
  onDraftChange,
  onSend,
  compact,
  busy,
}) {
  function submit(event) {
    event.preventDefault();
    if (!busy) onSend(draft);
  }

  function handleKey(event) {
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      submit(event);
    }
  }

  return (
    <form
      className="mx-auto flex w-[min(660px,100%-32px)] shrink-0 items-end gap-2.5 rounded-[20px] border border-input bg-card p-3 pl-5 shadow-sm focus-within:border-ring focus-within:ring-3 focus-within:ring-ring/30"
      onSubmit={submit}
    >
      <label className="sr-only" htmlFor="chat-question">
        Sua pergunta
      </label>
      <Textarea
        ref={inputRef}
        id="chat-question"
        rows={compact ? 1 : 2}
        className={`min-w-0 flex-1 resize-none border-0 px-0 py-2.5 leading-6 shadow-none focus-visible:ring-0 md:text-base ${compact ? "max-h-[min(22dvh,160px)] min-h-11" : "max-h-40 min-h-21"}`}
        maxLength={maxQuestionLength}
        value={draft}
        onChange={(event) => onDraftChange(event.currentTarget.value)}
        onKeyDown={handleKey}
        placeholder={
          compact
            ? "Pergunte sobre outro produto…"
            : "Digite o nome ou o código do produto…"
        }
      />
      <Button
        type="submit"
        className="size-11 shrink-0 rounded-full p-0"
        aria-label="Enviar"
        disabled={busy || !draft.trim()}
      >
        <ArrowUp size={22} />
      </Button>
    </form>
  );
}
