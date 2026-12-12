import { CalendarDays, FileUp, SearchX } from "lucide-react";
import { products, snapshotDate } from "../../shared/demoInventory.js";
import { Button } from "../../shared/ui/Button.jsx";
import { CatalogFilters } from "./CatalogFilters.jsx";
import { ProductTable } from "./ProductTable.jsx";
import { useCatalog } from "./useCatalog.js";

export function CatalogPage() {
  const { query, setQuery, filters, matches, sort, sortBy, reset } =
    useCatalog(products);
  return (
    <main className="page my-7 md:my-10">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1>Catálogo de estoque</h1>
          <p className="mt-2.5 flex items-center gap-2 text-sm text-muted">
            <CalendarDays size={16} /> Último balanço de exemplo: {snapshotDate}
          </p>
        </div>
        <Button asChild>
          <a href="#importar">
            <FileUp size={18} /> Importar planilha
          </a>
        </Button>
      </div>
      <CatalogFilters
        query={query}
        onQueryChange={setQuery}
        filters={filters}
      />
      <ProductTable products={matches} sort={sort} onSort={sortBy} />
      {!matches.length && (
        <div className="grid justify-items-center gap-4 px-4 py-10 text-center text-muted">
          <SearchX size={26} />
          <p>Nenhum produto corresponde aos filtros.</p>
          <Button type="button" variant="outline" onClick={reset}>
            Limpar filtros
          </Button>
        </div>
      )}
      <p className="mt-3.5 text-[13px] text-muted" role="status">
        {matches.length} de {products.length} produtos
      </p>
    </main>
  );
}
