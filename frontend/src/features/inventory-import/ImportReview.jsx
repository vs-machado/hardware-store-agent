import { useState } from "react";
import { formatNumber } from "../../shared/format.js";

const countLabels = {
  new: "Novos",
  updated: "Atualizados",
  missing: "Ausentes",
  zero_quantity: "Zerados",
  negative_quantity: "Saldo negativo",
};

export function ImportReview({ preview, loading, onConfirm, onReset }) {
  const [confirmed, setConfirmed] = useState(false);

  function submit(event) {
    event.preventDefault();
    if (confirmed && !loading) onConfirm();
  }

  return (
    <form onSubmit={submit}>
      <h2 id="step-title">Revise a prévia</h2>
      <p className="mt-1 text-sm wrap-anywhere text-muted">
        Arquivo selecionado: <strong>{preview.fileName}</strong>
      </p>
      <dl className="mt-6 mb-3 grid grid-cols-2 gap-2 sm:grid-cols-5">
        {Object.entries(countLabels).map(([key, label]) => (
          <div className="rounded-xl bg-soft p-3" key={key}>
            <dt className="text-[13px] text-muted">{label}</dt>
            <dd className="mt-1 text-2xl font-medium tabular-nums">
              {formatNumber(preview.counts[key])}
            </dd>
          </div>
        ))}
      </dl>
      <p className="text-sm text-muted">
        Um produto zerado ou com saldo negativo também pode contar como novo ou
        atualizado.
      </p>
      <p className="mt-6 mb-4 rounded-xl bg-amber-50 p-4 text-sm text-amber-900">
        Produtos ausentes, zerados ou com saldo negativo ficarão indisponíveis.
      </p>
      <label className="flex items-start gap-3 text-sm">
        <input
          type="checkbox"
          className="mt-0.5 size-4 shrink-0 accent-accent"
          checked={confirmed}
          disabled={loading}
          onChange={(event) => setConfirmed(event.currentTarget.checked)}
        />
        Confirmo que a planilha representa o estoque completo da loja.
      </label>
      <div className="mt-5 flex flex-wrap gap-3">
        <button
          type="submit"
          className="action"
          disabled={!confirmed || loading}
        >
          {loading ? "Aplicando…" : "Aplicar estoque"}
        </button>
        <button
          type="button"
          className="secondary"
          disabled={loading}
          onClick={onReset}
        >
          Trocar arquivo
        </button>
      </div>
    </form>
  );
}
