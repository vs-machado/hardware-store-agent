import { CalendarDays, FileUp, SearchX } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent } from "@/components/ui/tabs";
import { AdminAccess } from "../../shared/AdminAccess.jsx";
import { adminAuthorization } from "../../shared/adminAuthorization.js";
import { formatNumber, formatSnapshotDate } from "../../shared/format.js";
import { CatalogFilters } from "./CatalogFilters.jsx";
import { ProductTable, useProductTable } from "./ProductTable.jsx";
import { useCatalog } from "./useCatalog.js";

export function CatalogPage() {
  const [catalog, setCatalog] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function loadCatalog(username, password) {
    setLoading(true);
    setError("");
    try {
      const response = await fetch("/admin/inventory", {
        headers: { Authorization: adminAuthorization(username, password) },
      });
      if (response.status === 401 || response.status === 403) {
        setError("Entre com credenciais de administrador.");
        return;
      }
      if (!response.ok) throw new Error();
      setCatalog(await response.json());
    } catch {
      setError("Não foi possível carregar o estoque. Tente novamente.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="page my-7 md:my-10">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1>Catálogo de estoque</h1>
          {catalog?.snapshot_date && (
            <p className="mt-2.5 flex items-center gap-2 text-sm text-muted-foreground">
              <CalendarDays size={16} /> Último balanço:{" "}
              {formatSnapshotDate(catalog.snapshot_date)}
            </p>
          )}
        </div>
        <Button asChild>
          <a href="#importar">
            <FileUp size={18} /> Importar planilha
          </a>
        </Button>
      </div>
      {error && (
        <p role="alert" className="mt-4 text-destructive">
          {error}
        </p>
      )}
      {catalog ? (
        <CatalogResults products={catalog.items} />
      ) : (
        <div className="panel mt-7 p-4">
          {loading && <p role="status">Carregando estoque…</p>}
          <fieldset disabled={loading}>
            <AdminAccess onContinue={loadCatalog} />
          </fieldset>
        </div>
      )}
    </main>
  );
}

function CatalogResults({ products }) {
  const { query, setQuery, filters, matches, selected, selectFilter, reset } =
    useCatalog(products);
  const table = useProductTable(matches);
  if (!products.length) {
    return (
      <p className="mt-7 text-muted-foreground">Nenhum produto cadastrado.</p>
    );
  }

  return (
    <Tabs value={selected} onValueChange={selectFilter} className="mt-7 gap-4">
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
          {formatNumber(matches.length)} de {formatNumber(products.length)}{" "}
          produtos
        </p>
      </TabsContent>
    </Tabs>
  );
}
