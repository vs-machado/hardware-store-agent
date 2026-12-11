import { useEffect, useRef, useState } from "react";

const countLabels = {
  new: "Novos",
  updated: "Atualizados",
  missing: "Ausentes",
  zero_quantity: "Zerados",
  negative_quantity: "Saldo negativo",
};

const steps = ["Selecionar", "Revisar"];
const numberFormat = new Intl.NumberFormat("pt-BR");

export function InventoryImport() {
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const heading = useRef(null);

  useEffect(() => {
    if (preview) heading.current?.focus();
  }, [preview]);

  async function selectFile(event) {
    const file = event.currentTarget.files?.[0];
    event.currentTarget.value = "";
    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".xls")) {
      setError("Selecione uma planilha no formato .xls.");
    } else if (file.size === 0) {
      setError("O arquivo selecionado está vazio.");
    } else if (file.size > 10 * 1024 * 1024) {
      setError("Selecione uma planilha de até 10 MiB.");
    } else {
      setError("");
      setLoading(true);
      try {
        const response = await fetch("/admin/imports/preview", {
          method: "POST",
          headers: { "Content-Type": "application/vnd.ms-excel" },
          body: file,
        });
        if (response.status === 422) {
          setError(
            "A planilha é inválida. Confira as colunas e os dados do estoque.",
          );
        } else if (response.status === 413) {
          setError("Selecione uma planilha de até 10 MiB.");
        } else if (!response.ok) {
          setError("Não foi possível consultar o catálogo. Tente novamente.");
        } else {
          setPreview({ fileName: file.name, counts: await response.json() });
        }
      } catch {
        setError("Não foi possível gerar a prévia. Tente novamente.");
      } finally {
        setLoading(false);
      }
    }
  }

  const stepIndex = preview ? 1 : 0;

  return (
    <main>
      <div className="intro">
        <a href="#estoque" className="eyebrow">
          Voltar ao catálogo
        </a>
        <h1>Importar estoque</h1>
        <p>Compare sua planilha com o estoque atual do catálogo.</p>
        <p className="demo-note">
          A prévia analisa a planilha sem alterar o estoque.
        </p>
      </div>

      <ol className="steps" aria-label="Etapas da importação">
        {steps.map((step, index) => (
          <li
            key={step}
            aria-current={index === stepIndex ? "step" : undefined}
          >
            <span className="step-number" aria-hidden="true">
              {index + 1}
            </span>
            {step}
          </li>
        ))}
      </ol>

      <section className="panel" aria-labelledby="step-title">
        {!preview && (
          <>
            <h2 id="step-title" ref={heading} tabIndex={-1}>
              Selecione a planilha
            </h2>
            <p id="file-help">
              Use o balanço completo de uma única loja, no formato .xls.
            </p>
            <div className="file-area">
              <label htmlFor="inventory-file">Arquivo de estoque</label>
              <input
                id="inventory-file"
                type="file"
                accept=".xls"
                disabled={loading}
                aria-describedby={error ? "file-help file-error" : "file-help"}
                aria-invalid={Boolean(error)}
                onChange={selectFile}
              />
              {error && (
                <p id="file-error" role="alert" className="error">
                  {error}
                </p>
              )}
              {loading && <p role="status">Gerando a prévia do estoque…</p>}
            </div>
          </>
        )}

        {preview && (
          <>
            <h2 id="step-title" ref={heading} tabIndex={-1}>
              Revise a prévia
            </h2>
            <p className="file-name">
              Arquivo selecionado: <strong>{preview.fileName}</strong>
            </p>
            <dl className="counts">
              {Object.entries(countLabels).map(([key, label]) => (
                <div className="count" key={key}>
                  <dt>{label}</dt>
                  <dd>{numberFormat.format(preview.counts[key])}</dd>
                </div>
              ))}
            </dl>
            <p className="count-note">
              Um produto zerado ou com saldo negativo também pode contar como
              novo ou atualizado.
            </p>
            <p className="notice">Nenhum dado do catálogo foi alterado.</p>
            <div className="actions">
              <button
                className="secondary"
                type="button"
                onClick={() => setPreview(null)}
              >
                Trocar arquivo
              </button>
            </div>
          </>
        )}
      </section>
    </main>
  );
}
