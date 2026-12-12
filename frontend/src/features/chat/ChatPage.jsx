import { ArrowUpRight, MessagesSquare } from "lucide-react";
import { useRef } from "react";
import { snapshotDate } from "../../shared/demoInventory.js";
import { ProductIcon } from "../../shared/Product.jsx";
import { ChatComposer } from "./ChatComposer.jsx";
import { ChatHistory } from "./ChatHistory.jsx";
import { Conversation } from "./Conversation.jsx";
import { findDemoProducts } from "./demoSearch.js";
import { useChat } from "./useChat.js";

const suggestions = [
  { question: "Vocês têm trena de 5 m?", code: "001058" },
  { question: "Quanto custa a fita veda rosca?", code: "001024" },
];

export function ChatPage({ historyContainer }) {
  const input = useRef(null);
  const { threads, active, draft, setDraft, openThread, startThread, send } =
    useChat(findDemoProducts);
  const hasTurns = Boolean(active?.turns.length);

  function handleSend(text) {
    send(text);
    input.current.focus({ preventScroll: true });
  }

  function selectThread(id) {
    if (id === undefined) startThread();
    else openThread(id);
    input.current.focus({ preventScroll: true });
  }

  return (
    <main className="flex h-full flex-col bg-background">
      <ChatHistory
        container={historyContainer}
        threads={threads}
        activeId={active?.id}
        onOpen={selectThread}
        onNew={() => selectThread()}
      />
      <div
        className={`flex min-h-0 min-w-0 flex-1 flex-col ${hasTurns ? "pb-3 md:pb-6" : "overflow-auto pt-8 pb-[clamp(32px,11vh,120px)]"}`}
      >
        {hasTurns ? (
          <header className="mx-auto flex w-[min(660px,100%-32px)] items-center justify-between gap-2 border-b border-border py-3 md:py-5 [@media(max-height:520px)]:sr-only">
            <h1 className="text-[17px] font-medium tracking-tight">
              Chat de balcão
            </h1>
            <p className="text-xs text-muted-foreground">Catálogo de exemplo</p>
          </header>
        ) : (
          <header className="mt-auto mb-6 px-4 text-center">
            <MessagesSquare
              className="mx-auto mb-5 text-primary"
              size={34}
              strokeWidth={1.6}
            />
            <h1 className="text-[clamp(28px,3vw,36px)] font-medium">
              O que você procura?
            </h1>
            <p className="mt-2.5 text-[15px] text-muted-foreground">
              Consulte preços e disponibilidade no catálogo de exemplo.
            </p>
          </header>
        )}
        {hasTurns && (
          <Conversation turns={active.turns} snapshotDate={snapshotDate} />
        )}
        <ChatComposer
          inputRef={input}
          compact={hasTurns}
          draft={draft}
          onDraftChange={setDraft}
          onSend={handleSend}
        />
        {!hasTurns && (
          <div className="mx-auto mt-5 mb-auto grid w-[min(660px,100%-32px)] gap-2 md:grid-cols-2 md:gap-3">
            {suggestions.map(({ question, code }) => (
              <button
                className="flex items-center gap-2.5 rounded-xl border border-border bg-card text-sm px-3 py-2 text-left hover:bg-muted md:py-3"
                key={code}
                type="button"
                onClick={() => handleSend(question)}
              >
                <ProductIcon code={code} />
                <span>{question}</span>
                <ArrowUpRight
                  className="ml-auto text-muted-foreground"
                  size={16}
                />
              </button>
            ))}
          </div>
        )}
      </div>
    </main>
  );
}
