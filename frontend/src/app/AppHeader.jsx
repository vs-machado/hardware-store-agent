import {
  Bolt,
  Boxes,
  FileUp,
  FlaskConical,
  MessageSquareText,
  ScanSearch,
} from "lucide-react";

const destinations = [
  ["catalog", "#estoque", "Estoque", Boxes],
  ["enrichment", "#enriquecimento", "Enriquecimento", ScanSearch],
  ["import", "#importar", "Importar", FileUp],
  ["chat", "#chat", "Chat", MessageSquareText],
];

export function AppHeader({ view }) {
  return (
    <header className="shrink-0 bg-navy px-3 text-white lg:sticky lg:top-0 lg:flex lg:h-dvh lg:w-56 lg:flex-col lg:px-4 lg:py-7">
      <div className="flex items-center gap-2.5 py-2 lg:px-2 lg:py-0">
        <span className="grid size-9 place-items-center rounded-xl bg-amber-400 text-navy lg:size-11">
          <Bolt size={26} strokeWidth={2.6} />
        </span>
        <span className="text-xl font-bold tracking-tight lg:text-2xl">
          ÉFácil{" "}
          <span className="text-xs font-medium tracking-wide text-blue-200 lg:block">
            Ferragista
          </span>
        </span>
      </div>
      <nav
        className="flex justify-between gap-1 pb-2 lg:mt-12 lg:flex-col lg:gap-2"
        aria-label="Navegação principal"
      >
        <p className="mb-2 hidden px-3 text-[11px] font-semibold tracking-widest text-blue-200 uppercase lg:block">
          Menu principal
        </p>
        {destinations.map(([id, href, label, Icon]) => (
          <a
            key={id}
            href={href}
            aria-current={view === id ? "page" : undefined}
            className="flex min-h-11 flex-1 flex-col items-center justify-center gap-1 rounded-lg px-1 text-[11px] font-medium text-blue-100 transition-colors hover:bg-white/10 aria-[current=page]:bg-accent aria-[current=page]:text-white sm:flex-row sm:gap-3 sm:text-sm lg:flex-none lg:justify-start lg:px-3"
          >
            <Icon size={18} />
            {label}
          </a>
        ))}
      </nav>
      <span className="absolute top-4 right-4 inline-flex items-center gap-2 text-xs text-blue-100 lg:static lg:mt-auto lg:border-t lg:border-white/15 lg:px-3 lg:pt-5">
        <FlaskConical className="text-amber-400" size={16} /> Demonstração
      </span>
    </header>
  );
}
