import { History, MessageSquare, Plus, X } from "lucide-react";
import { useLayoutEffect, useRef } from "react";
import { Button } from "../../shared/ui/Button.jsx";

function ThreadList({ threads, activeId, onOpen }) {
  if (!threads.length)
    return (
      <p className="px-3 py-2 text-sm text-muted">
        Suas conversas aparecerão aqui.
      </p>
    );
  return (
    <ul className="space-y-1 pb-3">
      {threads.map(({ id, turns }) => {
        const title = turns[0]?.question ?? "Conversa sem título";
        return (
          <li key={id}>
            <button
              className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left font-normal text-muted hover:bg-rule focus-visible:-outline-offset-2 aria-[current=true]:bg-tint aria-[current=true]:font-medium aria-[current=true]:text-accent"
              type="button"
              title={title}
              aria-current={id === activeId ? "true" : undefined}
              onClick={() => onOpen(id)}
            >
              <MessageSquare size={16} />{" "}
              <span className="truncate">{title}</span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

export function ChatHistory({ threads, activeId, onOpen, onNew }) {
  const dialog = useRef(null);
  const sidebar = useRef(null);
  const newest = threads[0];
  useLayoutEffect(() => {
    if (newest) sidebar.current.scrollTop = 0;
  }, [newest]);

  function select(id) {
    dialog.current.close();
    onOpen(id);
  }

  const list = (
    <ThreadList threads={threads} activeId={activeId} onOpen={select} />
  );
  const create = (
    <Button
      type="button"
      variant="outline"
      className="shrink-0 justify-start"
      onClick={onNew}
    >
      <Plus size={18} /> Nova conversa
    </Button>
  );

  return (
    <>
      <aside
        className="hidden w-[clamp(232px,22vw,280px)] shrink-0 flex-col border-r border-rule bg-white px-4 pt-6 md:flex"
        aria-label="Histórico de conversas"
      >
        {create}
        <h2 className="mx-3 mt-8 mb-2.5 text-[13px] font-medium tracking-normal text-muted">
          Histórico
        </h2>
        <div className="overflow-y-auto overscroll-contain" ref={sidebar}>
          {list}
        </div>
      </aside>
      <div className="flex items-center justify-between border-b border-rule px-4 py-2 md:hidden">
        <button
          className="inline-flex items-center gap-2"
          type="button"
          onClick={() => dialog.current.showModal()}
        >
          <History size={17} /> Histórico
        </button>
        {create}
      </div>
      <dialog
        ref={dialog}
        aria-label="Histórico de conversas"
        className="m-auto max-h-[76dvh] w-[min(24rem,100%-32px)] rounded-2xl bg-white px-4 pb-3 text-inherit backdrop:bg-black/30"
      >
        <div className="sticky top-0 flex items-center justify-between bg-white py-2.5">
          <h2>Histórico</h2>
          <button
            type="button"
            className="grid size-11 place-items-center"
            aria-label="Fechar histórico"
            onClick={() => dialog.current.close()}
          >
            <X size={20} />
          </button>
        </div>
        {list}
      </dialog>
    </>
  );
}
