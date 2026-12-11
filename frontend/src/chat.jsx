import { useRef, useState } from "react";
import { Availability } from "./catalog.jsx";
import {
  formatNumber,
  formatPrice,
  products,
  searchText,
  snapshotDate,
} from "./demo-inventory.js";

const suggestions = [
  "Vocês têm trena de 5 m?",
  "Quanto custa a fita veda rosca?",
];

function findDemoProducts(question) {
  const query = searchText(question);
  return products.filter(
    ({ code, keyword, quantity }) =>
      quantity > 0 && (query.includes(keyword) || query.includes(code)),
  );
}

export function Chat() {
  const [threads, setThreads] = useState([]);
  const [activeId, setActiveId] = useState(null);
  const [draft, setDraft] = useState("");
  const [historyInitiallyOpen] = useState(
    () => window.matchMedia("(min-width: 768px)").matches,
  );
  const nextTurnId = useRef(0);
  const turns = threads.find(({ id }) => id === activeId)?.turns ?? [];

  function openThread(id) {
    setActiveId(id);
    setDraft("");
  }

  function send(text) {
    const question = text.trim();
    if (!question) return;
    const turn = {
      id: nextTurnId.current++,
      question,
      matches: findDemoProducts(question),
    };
    if (activeId === null) {
      setActiveId(turn.id);
      setThreads((previous) => [{ id: turn.id, turns: [turn] }, ...previous]);
    } else {
      setThreads((previous) =>
        previous.map((thread) =>
          thread.id === activeId
            ? { ...thread, turns: [...thread.turns, turn] }
            : thread,
        ),
      );
    }
    setDraft("");
  }

  return (
    <main className="chat-layout">
      <aside className="chat-history" aria-label="Histórico de conversas">
        <button
          type="button"
          className="secondary new-thread"
          onClick={() => openThread(null)}
        >
          Nova conversa
        </button>
        <details open={historyInitiallyOpen}>
          <summary>Histórico</summary>
          {threads.length ? (
            <ul>
              {threads.map(({ id, turns: [first] }) => (
                <li key={id}>
                  <button
                    type="button"
                    aria-current={id === activeId ? "true" : undefined}
                    onClick={() => openThread(id)}
                  >
                    {first.question}
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p>Nenhuma conversa nesta sessão.</p>
          )}
        </details>
      </aside>
      <div className={`chat-content${turns.length ? " has-turns" : ""}`}>
        <header className="chat-heading">
          <h1>{turns.length ? "Chat de balcão" : "O que você procura?"}</h1>
          <p>Respostas simuladas a partir de um catálogo de exemplo.</p>
        </header>
        {turns.length > 0 && (
          <div role="log" aria-label="Conversa">
            {turns.map(({ id, question, matches }) => (
              <section key={id} className="turn">
                <h2>{question}</h2>
                {matches.length ? (
                  <>
                    <p>Encontrei no catálogo de exemplo:</p>
                    <ul className="product-cards">
                      {matches.map((product) => (
                        <li key={product.code}>
                          <h3>{product.name}</h3>
                          <p>
                            <strong>{formatPrice(product.price)}</strong> ·{" "}
                            {formatNumber(product.quantity)} {product.unit}
                          </p>
                          <Availability quantity={product.quantity} />
                        </li>
                      ))}
                    </ul>
                    <p className="demo-note">
                      Balanço de exemplo: {snapshotDate}
                    </p>
                  </>
                ) : (
                  <p>
                    Não encontrei um produto disponível no catálogo de exemplo.
                    Você pode informar o nome ou o código?
                  </p>
                )}
              </section>
            ))}
          </div>
        )}
        <form
          className="composer"
          onSubmit={(event) => {
            event.preventDefault();
            send(draft);
          }}
        >
          <label htmlFor="chat-question">Sua pergunta</label>
          <textarea
            id="chat-question"
            rows={2}
            value={draft}
            onChange={(event) => setDraft(event.currentTarget.value)}
            placeholder="Digite o nome ou o código do produto"
          />
          <button type="submit" disabled={!draft.trim()}>
            Enviar
          </button>
        </form>
        {!turns.length && (
          <div className="suggestions">
            {suggestions.map((question) => (
              <button
                key={question}
                type="button"
                className="secondary"
                onClick={() => send(question)}
              >
                {question}
              </button>
            ))}
          </div>
        )}
      </div>
    </main>
  );
}
