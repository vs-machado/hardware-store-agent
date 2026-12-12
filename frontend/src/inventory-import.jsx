import { useEffect, useRef, useState } from "react";

const countLabels = {
  new: "Novos",
  updated: "Atualizados",
  missing: "Ausentes",
  zero_quantity: "Zerados",
  negative_quantity: "Saldo negativo",
};

const steps = ["Selecionar", "Revisar", "Concluir"];
const numberFormat = new Intl.NumberFormat("pt-BR");

export function InventoryImport() {
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [authorization, setAuthorization] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [applied, setApplied] = useState(false);
  const heading = useRef(null);

  useEffect(() => {
    if (preview || applied) heading.current?.focus();
  }, [preview, applied]);

  function submitCredentials(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    try {
      setAuthorization(
        `Basic ${btoa(`${values.get("username")}:${values.get("password")}`)}`,
      );
      setError("");
      form.reset();
    } catch {
      setError("Use as credenciais fornecidas pelo administrador.");
    }
  }

  function resetPreview() {
    setPreview(null);
    setConfirmed(false);
    setApplied(false);
    setError("");
  }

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
        const query = new URLSearchParams({ filename: file.name });
        const response = await fetch(`/admin/imports/preview?${query}`, {
          method: "POST",
          headers: {
            Authorization: authorization,
            "Content-Type": "application/vnd.ms-excel",
          },
          body: file,
        });
        if (response.status === 401 || response.status === 403) {
          setAuthorization("");
          setError("Entre com credenciais de administrador.");
        } else if (response.status === 422) {
          setError(
            "A planilha é inválida. Confira as colunas e os dados do estoque.",
          );
        } else if (response.status === 413) {
          setError("Selecione uma planilha de até 10 MiB.");
        } else if (!response.ok) {
          setError("Não foi possível consultar o catálogo. Tente novamente.");
        } else {
          const result = await response.json();
          setPreview({ ...result, fileName: file.name });
        }
      } catch {
        setError("Não foi possível gerar a prévia. Tente novamente.");
      } finally {
        setLoading(false);
      }
    }
  }

  async function confirmImport(event) {
    event.preventDefault();
    if (!confirmed || loading || !preview) return;
    setError("");
    setLoading(true);
    try {
      const response = await fetch(
        `/admin/imports/${preview.import_run_id}/apply`,
        {
          method: "POST",
          headers: {
            Authorization: authorization,
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ confirmed: true }),
        },
      );
      if (response.status === 401 || response.status === 403) {
        resetPreview();
        setAuthorization("");
        setError("Entre novamente com credenciais de administrador.");
      } else if (response.status === 409 || response.status === 404) {
        setError(
          "A prévia não está mais válida. Selecione a planilha novamente.",
        );
        setConfirmed(false);
      } else if (!response.ok) {
        setError("Não foi possível confirmar a importação. Tente novamente.");
      } else {
        setApplied(true);
      }
    } catch {
      setError("Não foi possível confirmar a importação. Tente novamente.");
    } finally {
      setLoading(false);
    }
  }

  const stepIndex = applied ? 2 : preview ? 1 : 0;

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
        {!authorization && (
          <form onSubmit={submitCredentials}>
            <h2 id="step-title">Acesso de administrador</h2>
            <label htmlFor="import-username">Usuário</label>
            <input
              id="import-username"
              name="username"
              autoComplete="username"
              required
            />
            <label htmlFor="import-password">Senha</label>
            <input
              id="import-password"
              name="password"
              type="password"
              autoComplete="current-password"
              required
            />
            {error && (
              <p role="alert" className="error">
                {error}
              </p>
            )}
            <div className="actions">
              <button type="submit">Continuar</button>
            </div>
          </form>
        )}

        {authorization && !preview && (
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

        {preview && !applied && (
          <form onSubmit={confirmImport}>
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
            <p className="notice">
              Produtos ausentes, zerados ou com saldo negativo ficarão
              indisponíveis.
            </p>
            <label className="confirmation">
              <input
                type="checkbox"
                checked={confirmed}
                disabled={loading}
                onChange={(event) => setConfirmed(event.currentTarget.checked)}
              />
              Confirmo que a planilha representa o estoque completo da loja.
            </label>
            {error && (
              <p role="alert" className="error">
                {error}
              </p>
            )}
            <div className="actions">
              <button type="submit" disabled={!confirmed || loading}>
                {loading ? "Aplicando…" : "Aplicar estoque"}
              </button>
              <button
                className="secondary"
                type="button"
                disabled={loading}
                onClick={resetPreview}
              >
                Trocar arquivo
              </button>
            </div>
          </form>
        )}

        {applied && (
          <>
            <h2 id="step-title" ref={heading} tabIndex={-1}>
              Estoque atualizado
            </h2>
            <p>Importação nº {preview.import_run_id} concluída.</p>
            <button type="button" onClick={resetPreview}>
              Nova importação
            </button>
          </>
        )}
      </section>
    </main>
  );
}
