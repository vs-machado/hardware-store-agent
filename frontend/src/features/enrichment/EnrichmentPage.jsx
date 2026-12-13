import { lazy, Suspense, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { AdminAccess } from "../../shared/AdminAccess.jsx";
import { adminAuthorization } from "../../shared/adminAuthorization.js";
import { formatNumber, searchText } from "../../shared/format.js";
import { StatusBadge } from "../../shared/StatusBadge.jsx";
import { EvidenceDialog } from "./EvidenceDialog.jsx";

const CatalogAdmin = lazy(() => import("./CatalogAdmin.jsx"));

function CatalogPanel() {
  const [open, setOpen] = useState(false);
  return (
    <details
      className="panel p-4 md:p-6"
      onToggle={(event) => setOpen(event.currentTarget.open)}
    >
      <summary className="cursor-pointer font-medium">
        Catálogos PDF · Administração
      </summary>
      {open && (
        <Suspense fallback={<p>Carregando…</p>}>
          <CatalogAdmin />
        </Suspense>
      )}
    </details>
  );
}

const states = {
  pending: { label: "Pendente", tone: "neutral" },
  failed: { label: "Falha", tone: "negative" },
  candidate: {
    label: "Candidato incerto",
    tone: "uncertain",
  },
  confirmed: { label: "Confirmado", tone: "positive" },
};

function AnalysisProgress({ counts }) {
  const total =
    counts.pending + counts.failed + counts.candidate + counts.confirmed;
  const analyzed = counts.confirmed + counts.candidate;
  return (
    <section
      className="panel p-4 max-[380px]:p-3 md:p-6"
      aria-label="Progresso"
    >
      <p className="font-medium">
        {formatNumber(analyzed)} de {formatNumber(total)} produtos analisados
      </p>
      <Progress
        aria-label="Produtos analisados"
        className="my-3 h-1.5"
        value={total ? (100 * analyzed) / total : 0}
      />
      <div className="grid auto-rows-fr grid-cols-2 gap-2 text-sm lg:grid-cols-4">
        {Object.entries(states).map(([key, state]) => (
          <Badge
            variant="outline"
            className="min-h-7 w-full rounded-md whitespace-normal max-[380px]:px-1 max-[380px]:text-[11px] text-center tabular-nums"
            key={key}
          >
            {state.label} · {formatNumber(counts[key])}
          </Badge>
        ))}
      </div>
      <p className="mt-3 text-sm text-muted-foreground">
        “Confirmado” indica que a identidade do produto foi verificada. Os
        atributos ainda são provisórios.
      </p>
    </section>
  );
}

export function EnrichmentPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("all");

  async function loadProducts(username, password) {
    setLoading(true);
    setError("");
    try {
      const response = await fetch("/admin/enrichment", {
        headers: { Authorization: adminAuthorization(username, password) },
      });
      if (response.status === 401 || response.status === 403) {
        setError("Entre com credenciais de administrador.");
        return;
      }
      if (!response.ok) throw new Error();
      setData(await response.json());
    } catch {
      setError("Não foi possível carregar os produtos. Tente novamente.");
    } finally {
      setLoading(false);
    }
  }

  const term = searchText(query);
  const matches = data?.items.filter(
    (row) =>
      (status === "all" || row.status === status) &&
      searchText(`${row.code} ${row.name}`).includes(term),
  );
  return (
    <main className="page my-7 space-y-6 md:my-10">
      <h1>Enriquecimento de produtos</h1>
      <CatalogPanel />
      <h2>Análise de produtos</h2>
      {error && <p role="alert">{error}</p>}
      {loading ? (
        <p role="status">Carregando produtos…</p>
      ) : !data ? (
        <AdminAccess onContinue={loadProducts} />
      ) : (
        <>
          <AnalysisProgress counts={data.counts} />
          <div className="grid gap-4 text-sm sm:grid-cols-[1fr_15rem]">
            <label htmlFor="enrichment-search">
              Produto ou código
              <Input
                id="enrichment-search"
                type="search"
                className="mt-1 bg-card"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
              />
            </label>
            <div>
              <label htmlFor="status">Situação</label>
              <Select value={status} onValueChange={setStatus}>
                <SelectTrigger id="status" className="mt-1 w-full bg-card">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">Todas</SelectItem>
                  {Object.entries(states).map(([key, state]) => (
                    <SelectItem key={key} value={key}>
                      {state.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
          <div className="text-sm">
            <div className="panel overflow-hidden">
              <Table className="w-full text-left lg:min-w-[680px]">
                <TableHeader className="bg-muted/60 max-lg:sr-only">
                  <TableRow>
                    {["Produto", "Situação", "Evidências ou falha"].map(
                      (title) => (
                        <TableHead key={title} className="p-3 font-medium">
                          {title}
                        </TableHead>
                      ),
                    )}
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {matches.map((row) => (
                    <TableRow
                      key={row.code}
                      className="max-lg:grid max-lg:grid-cols-[minmax(0,1fr)_auto] max-[360px]:grid-cols-1 max-[360px]:[&>*]:col-span-full max-[360px]:[&>*]:justify-self-start max-lg:items-center max-lg:gap-2 max-lg:p-4 max-lg:[&>*]:p-0"
                    >
                      <TableHead
                        scope="row"
                        className="h-auto p-3 whitespace-normal wrap-anywhere font-medium"
                      >
                        {row.name}
                        <span className="block text-xs text-muted-foreground">
                          {row.code}
                        </span>
                      </TableHead>
                      <TableCell className="p-3 max-lg:justify-self-end">
                        <StatusBadge tone={states[row.status].tone}>
                          {states[row.status].label}
                        </StatusBadge>
                      </TableCell>
                      <TableCell className="max-lg:col-span-full px-3 whitespace-normal wrap-anywhere max-lg:text-[13px] lg:w-1/3">
                        {row.error && <p>{row.error}</p>}
                        {row.excerpt || row.source ? (
                          <EvidenceDialog row={row} />
                        ) : (
                          !row.error &&
                          (row.status === "pending"
                            ? "Aguardando análise"
                            : "Sem detalhes disponíveis")
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
            {!matches.length && (
              <p className="py-6 text-center text-muted-foreground">
                {data.items.length
                  ? "Nenhum produto corresponde aos filtros."
                  : "Nenhum produto cadastrado."}
              </p>
            )}
          </div>
        </>
      )}
    </main>
  );
}
