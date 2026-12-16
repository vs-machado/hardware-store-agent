import { ArrowDown } from "lucide-react";
import { useLayoutEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { adminAuthorization } from "../../shared/adminAuthorization.js";
import { formatNumber, formatPrice } from "../../shared/format.js";
import { Availability, ProductIcon } from "../../shared/Product.jsx";

const formatDate = new Intl.DateTimeFormat("pt-BR", { timeZone: "UTC" }).format;

function ChatAccess({ onRetry }) {
  const [error, setError] = useState("");

  function submit(event) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const username = data.get("username");
    const password = data.get("password");
    // The API's HTTP Basic parser accepts ASCII credentials.
    if (
      username.includes(":") ||
      !/^[ -~]+$/.test(username) ||
      !/^[ -~]+$/.test(password)
    ) {
      setError(
        "Use as credenciais da loja com caracteres ASCII e usuário sem dois-pontos.",
      );
      return;
    }
    onRetry(adminAuthorization(username, password));
  }

  return (
    <form onSubmit={submit} className="mt-3 grid max-w-sm gap-3">
      <label htmlFor="chat-username" className="grid gap-1 text-sm">
        Usuário
        <Input
          id="chat-username"
          name="username"
          autoComplete="username"
          required
        />
      </label>
      <label htmlFor="chat-password" className="grid gap-1 text-sm">
        Senha
        <Input
          id="chat-password"
          name="password"
          type="password"
          autoComplete="current-password"
          required
        />
      </label>
      {error && <p role="alert">{error}</p>}
      <Button type="submit" variant="outline">
        Entrar e consultar
      </Button>
    </form>
  );
}

function ProductAnswer({ products, snapshotDate }) {
  return (
    <>
      <ul className="mt-3 mb-1.5 grid gap-2">
        {products.map((product) => (
          <li
            key={product.code}
            className="flex items-center gap-2.5 max-sm:flex-wrap rounded-xl border border-border bg-white p-3 sm:gap-3.5 sm:p-4"
          >
            <ProductIcon code={product.code} />
            <div>
              <h3 className="text-sm font-[550] sm:text-[15px]">
                {product.name}
              </h3>
              <p className="mt-1 text-[13px] text-muted-foreground">
                Cód. {product.code} · {formatNumber(Number(product.quantity))}{" "}
                {product.unit}
              </p>
            </div>
            <div className="ml-auto grid max-sm:flex max-sm:w-full max-sm:items-center max-sm:justify-between shrink-0 justify-items-end gap-1 tabular-nums">
              <strong className="text-sm font-[550] sm:text-base">
                {formatPrice(Number(product.price))}
              </strong>
              <Availability quantity={Number(product.quantity)} />
            </div>
          </li>
        ))}
      </ul>
      {snapshotDate && (
        <p className="text-[13px] text-muted-foreground">
          Balanço de {formatDate(new Date(snapshotDate))}
        </p>
      )}
    </>
  );
}

function ChatAnswer({ turn, onRetry }) {
  switch (turn.status) {
    case "pending":
      return <p className="text-muted-foreground">Consultando o estoque…</p>;
    case "unauthorized":
      return (
        <>
          <p>
            {turn.message ??
              "Entre com sua conta da loja para consultar o estoque."}
          </p>
          {onRetry && <ChatAccess onRetry={onRetry} />}
        </>
      );
    case "error":
      return (
        <>
          <p role="alert">{turn.message}</p>
          {onRetry && turn.retryable && (
            <Button
              className="mt-3"
              variant="outline"
              onClick={() => onRetry()}
            >
              Tentar novamente
            </Button>
          )}
        </>
      );
    case "answered":
      return (
        <>
          <p className="whitespace-pre-wrap">{turn.answer}</p>
          {turn.action === "show" && (
            <ProductAnswer
              products={turn.products}
              snapshotDate={turn.snapshot_date}
            />
          )}
        </>
      );
    default:
      return null;
  }
}

export function Conversation({ turns, onRetry }) {
  const log = useRef(null);
  const [showLatest, setShowLatest] = useState(false);
  const latest = turns.at(-1);

  useLayoutEffect(() => {
    if (latest) log.current.scrollTop = log.current.scrollHeight;
    setShowLatest(false);
  }, [latest]);

  return (
    <div className="relative min-h-0 flex-1">
      <div
        ref={log}
        role="log"
        aria-label="Conversa"
        className="h-full overflow-y-auto overscroll-contain px-4 focus-visible:-outline-offset-2 md:px-6"
        // biome-ignore lint/a11y/noNoninteractiveTabindex: keyboard users must be able to scroll the conversation independently.
        tabIndex={0}
        onScroll={({ currentTarget: el }) =>
          setShowLatest(el.scrollHeight - el.scrollTop - el.clientHeight > 80)
        }
      >
        {turns.map((turn) => (
          <section
            key={turn.id}
            className="mx-auto max-w-[660px] pt-6 pb-3 wrap-anywhere last:pb-6"
          >
            <h2 className="mb-5 ml-auto w-fit max-w-[86%] rounded-[18px] rounded-br-sm bg-secondary px-4.5 py-3 text-base font-normal tracking-normal whitespace-pre-wrap text-foreground">
              {turn.question}
            </h2>
            <ChatAnswer
              turn={turn}
              onRetry={turn === latest ? onRetry : undefined}
            />
          </section>
        ))}
      </div>
      {showLatest && (
        <Button
          type="button"
          aria-label="Ir para a última mensagem"
          variant="outline"
          className="absolute bottom-3 left-1/2 size-11 -translate-x-1/2 rounded-full p-0 shadow-sm"
          onClick={() => {
            log.current.scrollTop = log.current.scrollHeight;
          }}
        >
          <ArrowDown size={18} />
        </Button>
      )}
    </div>
  );
}
