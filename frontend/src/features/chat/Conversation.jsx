import { ArrowDown } from "lucide-react";
import { useLayoutEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { formatNumber, formatPrice } from "../../shared/format.js";
import { Availability, ProductIcon } from "../../shared/Product.jsx";

function ProductAnswer({ matches, snapshotDate }) {
  if (!matches.length)
    return (
      <p>
        Não encontrei um produto disponível no catálogo de exemplo. Você pode
        informar o nome ou o código?
      </p>
    );
  return (
    <>
      <p>Encontrei no catálogo de exemplo:</p>
      <ul className="mt-3 mb-1.5 grid gap-2">
        {matches.map((product) => (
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
                Cód. {product.code} · {formatNumber(product.quantity)}{" "}
                {product.unit}
              </p>
            </div>
            <div className="ml-auto grid max-sm:flex max-sm:w-full max-sm:items-center max-sm:justify-between shrink-0 justify-items-end gap-1 tabular-nums">
              <strong className="text-sm font-[550] sm:text-base">
                {formatPrice(product.price)}
              </strong>
              <Availability quantity={product.quantity} />
            </div>
          </li>
        ))}
      </ul>
      <p className="text-[13px] text-muted-foreground">
        Balanço de exemplo: {snapshotDate}
      </p>
    </>
  );
}

export function Conversation({ turns, snapshotDate }) {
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
        {turns.map(({ id, question, matches }) => (
          <section
            key={id}
            className="mx-auto max-w-[660px] pt-6 pb-3 wrap-anywhere last:pb-6"
          >
            <h2 className="mb-5 ml-auto w-fit max-w-[86%] rounded-[18px] rounded-br-sm bg-secondary px-4.5 py-3 text-base font-normal tracking-normal whitespace-pre-wrap text-foreground">
              {question}
            </h2>
            <ProductAnswer matches={matches} snapshotDate={snapshotDate} />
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
