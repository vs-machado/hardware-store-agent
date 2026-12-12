import { Boxes, CircleCheck, PackageX, Search } from "lucide-react";

const styles = {
  all: [Boxes, "bg-blue-100 text-blue-700"],
  available: [CircleCheck, "bg-emerald-100 text-emerald-800"],
  unavailable: [PackageX, "bg-rose-100 text-rose-800"],
};

export function CatalogFilters({ filters, query, onQueryChange }) {
  return (
    <div className="mt-6 mb-4">
      <fieldset
        className="grid grid-cols-3 gap-2 sm:gap-4"
        aria-label="Disponibilidade"
      >
        {filters.map(({ id, label, count, selected, select }) => {
          const [Icon, color] = styles[id];
          return (
            <button
              type="button"
              key={id}
              aria-pressed={selected}
              onClick={select}
              className="panel flex flex-col items-center gap-1 px-1 py-3 hover:border-accent aria-pressed:border-accent aria-pressed:ring-1 aria-pressed:ring-accent sm:flex-row sm:gap-4 sm:p-5 sm:text-left"
            >
              <span
                className={`grid size-8 place-items-center rounded-xl sm:size-12 ${color}`}
              >
                <Icon size={21} />
              </span>
              <span className="text-[10px] text-muted min-[370px]:text-xs sm:text-sm">
                {label}{" "}
                <strong className="block text-xl font-bold text-ink tabular-nums sm:text-2xl">
                  {count}
                </strong>
              </span>
            </button>
          );
        })}
      </fieldset>
      <label className="mt-6 flex min-h-11 w-full items-center gap-2 rounded-xl border border-line bg-white px-3.5 text-muted focus-within:border-accent focus-within:ring-3 focus-within:ring-tint sm:max-w-sm">
        <Search size={17} />
        <span className="sr-only">Buscar produto</span>
        <input
          className="w-full min-w-0 text-ink outline-none md:text-sm"
          type="search"
          placeholder="Buscar por nome ou código"
          value={query}
          onChange={(event) => onQueryChange(event.currentTarget.value)}
        />
      </label>
    </div>
  );
}
