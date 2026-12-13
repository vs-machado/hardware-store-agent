import { lazy, Suspense, useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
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
import { formatNumber, searchText } from "../../shared/format.js";
import { StatusBadge } from "../../shared/StatusBadge.jsx";
import { demoService } from "./demoService.js";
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

function AnalysisProgress({ rows }) {
  const counts = Object.fromEntries(
    Object.keys(states).map((key) => [
      key,
      rows.filter((row) => row.status === key).length,
    ]),
  );
  const analyzed = counts.confirmed + counts.candidate;
  return (
    <section
      className="panel p-4 max-[380px]:p-3 md:p-6"
      aria-label="Progresso"
    >
      <p className="font-medium">
        {formatNumber(analyzed)} de {formatNumber(rows.length)} produtos
        analisados
      </p>
      <Progress
        aria-label="Produtos analisados"
        className="my-3 h-1.5"
        value={rows.length ? (100 * analyzed) / rows.length : 0}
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
    </section>
  );
}

export function EnrichmentPage({ service = demoService }) {
  const [rows, setRows] = useState(null);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("all");
  const [busy, setBusy] = useState(null);
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let active = true;
    service.list().then(
      (data) => {
        if (active) setRows(data);
      },
      () => {
        if (active) setFailed(true);
      },
    );
    return () => {
      active = false;
    };
  }, [service]);

  async function retry(code) {
    setBusy(code);
    setMessage("");
    try {
      const updated = await service.retry(code);
      setRows((current) =>
        current.map((row) => (row.code === code ? updated : row)),
      );
      setMessage(`Produto ${code} enviado para reprocessamento.`);
    } catch {
      setMessage(
        `Não foi possível reprocessar o produto ${code}. Tente novamente.`,
      );
    } finally {
      setBusy(null);
    }
  }

  const term = searchText(query);
  const matches = rows?.filter(
    (row) =>
      (status === "all" || row.status === status) &&
      searchText(`${row.code} ${row.name}`).includes(term),
  );
  return (
    <main className="page my-7 space-y-6 md:my-10">
      <div>
        <h1>Enriquecimento de produtos</h1>
      </div>
      <CatalogPanel />
      <div>
        <h2>Análise de produtos</h2>
        {service === demoService && (
          <p className="mt-2 text-sm text-muted-foreground">
            Dados simulados. O reprocessamento apenas devolve o produto à fila
            de exemplo até a página ser recarregada.
          </p>
        )}
      </div>
      {failed ? (
        <p role="alert">
          Não foi possível carregar os produtos. Recarregue a página.
        </p>
      ) : !rows ? (
        <p role="status">Carregando produtos…</p>
      ) : (
        <>
          <AnalysisProgress rows={rows} />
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
            <p role="status" className="mb-2 text-muted-foreground">
              {message}
            </p>
            <div className="panel overflow-hidden">
              <Table className="w-full text-left lg:min-w-[680px]">
                <TableHeader className="bg-muted/60 max-lg:sr-only">
                  <TableRow>
                    {["Produto", "Situação", "Evidências ou falha", "Ação"].map(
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
                        className="h-auto p-3 whitespace-normal font-medium"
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
                      <TableCell className="px-3 whitespace-normal wrap-anywhere max-lg:text-[13px] lg:w-1/3 max-[360px]:col-span-2">
                        {row.excerpt ? (
                          <EvidenceDialog row={row} />
                        ) : (
                          row.error || "Aguardando análise"
                        )}
                      </TableCell>
                      <TableCell className="p-3 max-lg:justify-self-end max-[360px]:col-span-2 max-[360px]:justify-self-start">
                        {row.status === "failed" ||
                        row.status === "candidate" ? (
                          <Button
                            variant="outline"
                            type="button"
                            disabled={busy !== null}
                            onClick={() => retry(row.code)}
                          >
                            {busy === row.code ? "Enviando…" : "Reprocessar"}
                          </Button>
                        ) : (
                          <span className="max-lg:hidden">—</span>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
            {!matches.length && (
              <p className="py-6 text-center text-muted-foreground">
                Nenhum produto corresponde aos filtros.
              </p>
            )}
          </div>
        </>
      )}
    </main>
  );
}
