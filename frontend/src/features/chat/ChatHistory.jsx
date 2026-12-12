import { History, MessageSquare, Plus } from "lucide-react";
import { useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";

function ThreadList({ threads, activeId, onOpen }) {
  if (!threads.length)
    return (
      <p className="px-3 py-2 text-sm text-muted-foreground">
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
              className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left font-normal text-muted-foreground text-sm hover:bg-muted focus-visible:-outline-offset-2 aria-[current=true]:bg-muted aria-[current=true]:font-medium aria-[current=true]:text-foreground"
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

export function ChatHistory({ container, threads, activeId, onOpen, onNew }) {
  const [open, setOpen] = useState(false);
  const sidebar = useRef(null);
  const newest = threads[0];
  useLayoutEffect(() => {
    if (newest && sidebar.current) sidebar.current.scrollTop = 0;
  }, [newest]);

  function select(id) {
    setOpen(false);
    onOpen(id);
  }

  const list = (
    <ThreadList threads={threads} activeId={activeId} onOpen={select} />
  );
  const create = (
    <Button variant="outline" onClick={onNew}>
      <Plus /> Nova conversa
    </Button>
  );

  if (container)
    return createPortal(
      <aside
        className="flex h-full flex-col gap-3 border-t px-3 pt-4"
        aria-label="Histórico de conversas"
      >
        {create}
        <h2 className="mt-2 px-2 text-xs font-medium tracking-normal text-muted-foreground">
          Histórico
        </h2>
        <div ref={sidebar} className="overflow-y-auto overscroll-contain">
          {list}
        </div>
      </aside>,
      container,
    );

  return (
    <div className="flex items-center justify-between px-3 py-2">
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogTrigger asChild>
          <Button variant="ghost">
            <History /> Histórico
          </Button>
        </DialogTrigger>
        <DialogContent
          aria-describedby={undefined}
          className="max-h-[76dvh] grid-cols-1 grid-rows-[auto_minmax(0,1fr)]"
        >
          <DialogTitle>Histórico</DialogTitle>
          <div className="overflow-y-auto">{list}</div>
        </DialogContent>
      </Dialog>
      {create}
    </div>
  );
}
