import { Search } from "lucide-react";

export function CatalogFilters({ filters, query, onQueryChange }) {
  return (
    <div className="mt-6 mb-3.5 flex flex-wrap items-center justify-between gap-3 md:mt-9">
      <fieldset
        className="flex flex-wrap gap-0.5 md:gap-1.5"
        aria-label="Disponibilidade"
      >
        {filters.map(({ id, label, count, selected, select }) => (
          <button
            type="button"
            className="group inline-flex items-center gap-1 rounded-[10px] px-2 text-[13px] text-muted hover:bg-soft aria-pressed:bg-tint aria-pressed:text-accent md:gap-2 md:px-3 md:text-sm"
            key={id}
            aria-pressed={selected}
            onClick={select}
          >
            {label}{" "}
            <span className="rounded-md bg-soft px-1 py-0.5 text-xs tabular-nums group-aria-pressed:bg-white max-[380px]:hidden">
              {count}
            </span>
          </button>
        ))}
      </fieldset>
      <label className="flex min-h-11 w-full items-center gap-2 rounded-[10px] border border-line px-3.5 text-muted focus-within:border-accent focus-within:ring-3 focus-within:ring-tint max-md:order-first md:w-72">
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
