import { Bolt, Boxes, MessageSquareText } from "lucide-react";

const navLink =
  "inline-flex items-center gap-2 border-b-2 border-transparent hover:text-accent aria-[current=page]:border-accent aria-[current=page]:text-accent";

export function AppHeader({ view }) {
  return (
    <header className="shrink-0 border-b border-rule">
      <div className="page flex h-14 items-center gap-4 max-[360px]:gap-2 md:h-17 md:gap-16">
        <span className="inline-flex items-center gap-1 text-[17px] font-[650] tracking-[-0.045em] md:gap-2 md:text-[19px]">
          <Bolt
            size={29}
            strokeWidth={2.4}
            className="text-accent max-[360px]:hidden"
          />
          <span>
            ÉFácil{" "}
            <span className="hidden font-[450] md:inline">Ferragista</span>
          </span>
        </span>
        <nav
          className="flex h-full gap-3 text-sm font-medium text-muted md:gap-6"
          aria-label="Navegação principal"
        >
          <a
            className={navLink}
            href="#estoque"
            aria-current={view !== "chat" ? "page" : undefined}
          >
            <Boxes size={18} className="hidden sm:block" /> Estoque
          </a>
          <a
            className={navLink}
            href="#chat"
            aria-current={view === "chat" ? "page" : undefined}
          >
            <MessageSquareText size={18} className="hidden sm:block" /> Chat
          </a>
        </nav>
        <span className="ml-auto rounded-full bg-tint px-2 py-1 text-[11px] font-medium text-accent sm:px-3 sm:text-xs">
          {view === "import" ? "Administração" : "Demonstração"}
        </span>
      </div>
    </header>
  );
}
