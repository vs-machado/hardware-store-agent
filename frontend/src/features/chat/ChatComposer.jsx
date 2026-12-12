import { ArrowUp } from "lucide-react";
import { Button } from "../../shared/ui/Button.jsx";

export function ChatComposer({
  inputRef,
  draft,
  onDraftChange,
  onSend,
  compact,
}) {
  function submit(event) {
    event.preventDefault();
    onSend(draft);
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
      className="mx-auto flex w-[min(660px,100%-32px)] shrink-0 items-end gap-2.5 rounded-[20px] border border-[#ccd4d7] bg-white p-3 pl-5 shadow-lg shadow-blue-950/5 focus-within:border-accent focus-within:ring-3 focus-within:ring-tint"
      onSubmit={submit}
    >
      <label className="sr-only" htmlFor="chat-question">
        Sua pergunta
      </label>
      <textarea
        ref={inputRef}
        id="chat-question"
        rows={compact ? 1 : 2}
        className={`min-w-0 flex-1 field-sizing-content resize-none py-2.5 leading-6 outline-none placeholder:text-[#68777e] ${compact ? "max-h-[min(22dvh,160px)] min-h-11" : "max-h-40 min-h-21"}`}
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
        disabled={!draft.trim()}
      >
        <ArrowUp size={22} />
      </Button>
    </form>
  );
}
