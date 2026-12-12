import { useEffect, useState } from "react";
import { formatNumber, searchText } from "../../shared/format.js";
import { demoService } from "./demoService.js";

const states = {
  pending: { label: "Pendente", color: "bg-amber-50 text-amber-900" },
  failed: { label: "Falha", color: "bg-red-50 text-red-800" },
  candidate: {
    label: "Candidato incerto",
    color: "bg-amber-50 text-amber-900",
  },
  confirmed: { label: "Confirmado", color: "bg-green-50 text-green-800" },
};

function Progress({ rows }) {
  const counts = Object.fromEntries(
    Object.keys(states).map((key) => [
      key,
      rows.filter((row) => row.status === key).length,
    ]),
  );
  const analyzed = counts.confirmed + counts.candidate;
  return (
    <section
      className="rounded-xl border border-line p-4 md:p-6"
      aria-label="Progresso"
    >
      <p className="font-medium">
        {formatNumber(analyzed)} de {formatNumber(rows.length)} produtos
        analisados
      </p>
      <progress
        aria-label="Produtos analisados"
        className="my-3 block h-2 w-full overflow-hidden rounded-full accent-accent"
        value={analyzed}
        max={rows.length || 1}
      />
      <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm">
        {Object.entries(states).map(([key, state]) => (
          <span key={key}>
            {state.label} · {formatNumber(counts[key])}
          </span>
        ))}
      </div>
    </section>
  );
}

export function EnrichmentPage({ service = demoService }) {
  const [rows, setRows] = useState(null);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("");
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
      (!status || row.status === status) &&
      searchText(`${row.code} ${row.name}`).includes(term),
  );
  return (
    <main className="page my-7 space-y-6 md:my-14">
      <div>
        <h1>Enriquecimento de produtos</h1>
        {service === demoService && (
          <p className="mt-2 text-sm text-muted">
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
          <Progress rows={rows} />
          <div className="grid gap-4 text-sm sm:grid-cols-[1fr_15rem]">
            <label>
              Produto ou código
              <input
                type="search"
                className="mt-1 block h-11 w-full rounded-md border border-line px-3"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
              />
            </label>
            <label>
              Situação
              <select
                className="mt-1 block h-11 w-full rounded-md border border-line px-3"
                value={status}
                onChange={(event) => setStatus(event.target.value)}
              >
                <option value="">Todas</option>
                {Object.entries(states).map(([key, state]) => (
                  <option key={key} value={key}>
                    {state.label}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className="text-sm">
            <p role="status" className="mb-2 text-muted">
              {message}
            </p>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[680px] text-left">
                <thead className="bg-soft">
                  <tr>
                    {["Produto", "Situação", "Evidências ou falha", "Ação"].map(
                      (title) => (
                        <th key={title} className="p-3 font-medium">
                          {title}
                        </th>
                      ),
                    )}
                  </tr>
                </thead>
                <tbody>
                  {matches.map((row) => (
                    <tr key={row.code} className="border-b border-rule">
                      <th scope="row" className="p-3 font-normal">
                        {row.name}
                        <span className="block text-xs text-muted">
                          {row.code}
                        </span>
                      </th>
                      <td className="p-3">
                        <span
                          className={`whitespace-nowrap rounded-full px-2 py-1 text-xs font-medium ${states[row.status].color}`}
                        >
                          {states[row.status].label}
                        </span>
                      </td>
                      <td className="w-1/3 px-3 wrap-anywhere">
                        {row.excerpt ? (
                          <details>
                            <summary className="cursor-pointer py-3 text-[#1b61c9] underline">
                              Ver evidências
                            </summary>
                            {row.status === "candidate" && (
                              <p className="mb-2 text-amber-900">
                                Correspondência não confirmada.
                              </p>
                            )}
                            <p className="font-medium">{row.source}</p>
                            <p className="pb-3">{row.excerpt}</p>
                          </details>
                        ) : (
                          row.error || "Aguardando análise"
                        )}
                      </td>
                      <td className="p-3">
                        {row.status === "failed" ||
                        row.status === "candidate" ? (
                          <button
                            className="secondary"
                            type="button"
                            disabled={busy !== null}
                            onClick={() => retry(row.code)}
                          >
                            {busy === row.code ? "Enviando…" : "Reprocessar"}
                          </button>
                        ) : (
                          "—"
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!matches.length && (
              <p className="py-6 text-center text-muted">
                Nenhum produto corresponde aos filtros.
              </p>
            )}
          </div>
        </>
      )}
    </main>
  );
}
