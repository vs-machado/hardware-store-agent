import { CalendarDays, FileUp, SearchX } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent } from "@/components/ui/tabs";
import { products, snapshotDate } from "../../shared/demoInventory.js";
import { CatalogFilters } from "./CatalogFilters.jsx";
import { ProductTable, useProductTable } from "./ProductTable.jsx";
import { useCatalog } from "./useCatalog.js";

export function CatalogPage() {
  const { query, setQuery, filters, matches, selected, selectFilter, reset } =
    useCatalog(products);
  const table = useProductTable(matches);
  return (
    <main className="page my-7 md:my-10">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1>Catálogo de estoque</h1>
          <p className="mt-2.5 flex items-center gap-2 text-sm text-muted-foreground">
            <CalendarDays size={16} /> Último balanço: {snapshotDate}
          </p>
        </div>
        <Button asChild>
          <a href="#importar">
            <FileUp size={18} /> Importar planilha
          </a>
        </Button>
      </div>
      <Tabs
        value={selected}
        onValueChange={selectFilter}
        className="mt-7 gap-4"
      >
        <CatalogFilters
          table={table}
          query={query}
          onQueryChange={setQuery}
          filters={filters}
        />
        <TabsContent value={selected}>
          <ProductTable table={table} />
          {!matches.length && (
            <div className="grid justify-items-center gap-4 px-4 py-10 text-center text-muted-foreground">
              <SearchX size={26} />
              <p>Nenhum produto corresponde aos filtros.</p>
              <Button type="button" variant="outline" onClick={reset}>
                Limpar filtros
              </Button>
            </div>
          )}
          <p className="mt-3.5 text-[13px] text-muted-foreground" role="status">
            {matches.length} de {products.length} produtos
          </p>
        </TabsContent>
      </Tabs>
    </main>
  );
}
