import { useEffect, useEffectEvent, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { AdminAccess } from "../../shared/AdminAccess.jsx";
import { adminAuthorization } from "../../shared/adminAuthorization.js";
import { formatNumber } from "../../shared/format.js";
import { StatusBadge } from "../../shared/StatusBadge.jsx";

const states = {
  pending: ["Pendente", "neutral"],
  ready: ["Pronto", "positive"],
  failed: ["Falha", "negative"],
};

const errors = {
  409: "Este catálogo já foi enviado. Consulte os envios recentes.",
  413: "Selecione um PDF de até 200 MiB.",
  415: "Selecione um arquivo PDF.",
  422: "Confira os dados do catálogo e a validade do PDF.",
};

function validate({ brand, edition, source_url }, file) {
  if (!brand || !edition) return "Informe a marca e a edição.";
  if (!/^https?:\/\//i.test(source_url) || !URL.canParse(source_url))
    return "Informe um endereço de origem HTTP ou HTTPS.";
  if (!file.name.toLowerCase().endsWith(".pdf")) return errors[415];
  if (!file.size) return "O arquivo selecionado está vazio.";
  if (file.size > 200 * 1024 * 1024) return errors[413];
}

export default function CatalogAdmin() {
  const [authorization, setAuthorization] = useState("");
  const [catalogs, setCatalogs] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  const poll = useEffectEvent(() => refresh(authorization));
  useEffect(() => {
    if (busy || error || !catalogs?.some((item) => item.status === "pending"))
      return;
    const timer = setTimeout(() => poll(), 5000);
    return () => clearTimeout(timer);
  }, [busy, error, catalogs]);

  function login(username, password) {
    try {
      refresh(adminAuthorization(username, password));
    } catch {
      setError("Use as credenciais fornecidas pelo administrador.");
    }
  }

  async function request(auth, metadata, file) {
    setBusy(true);
    setError("");
    try {
      const headers = { Authorization: auth };
      const response = file
        ? await fetch(`/admin/catalogs?${new URLSearchParams(metadata)}`, {
            method: "POST",
            headers: { ...headers, "Content-Type": "application/pdf" },
            body: file,
          })
        : await fetch("/admin/catalogs", { headers });
      if (response.status === 401 || response.status === 403) {
        setAuthorization("");
        setCatalogs(null);
        setMessage("");
        setError("Entre com credenciais de administrador.");
        return;
      }
      if (!response.ok) {
        setError(
          errors[response.status] ||
            "Não foi possível concluir a operação. Tente novamente.",
        );
        return;
      }
      return await response.json();
    } catch {
      setError(
        "Não foi possível consultar o servidor. Verifique sua conexão e tente novamente.",
      );
    } finally {
      setBusy(false);
    }
  }

  async function refresh(auth) {
    const list = await request(auth);
    if (list) {
      setAuthorization(auth);
      setCatalogs(list);
    }
  }

  async function upload(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const metadata = {
      brand: data.get("brand").trim(),
      edition: data.get("edition").trim(),
      source_url: data.get("source_url").trim(),
    };
    const file = data.get("file");
    setMessage("");
    const problem = validate(metadata, file);
    if (problem) {
      setError(problem);
      return;
    }
    const item = await request(authorization, metadata, file);
    if (item) {
      setCatalogs(
        [item, ...catalogs.filter((row) => row.id !== item.id)].slice(0, 50),
      );
      setMessage(`Catálogo recebido: ${item.brand} — ${item.edition}.`);
      form.reset();
    }
  }

  return (
    <div className="mt-4 space-y-4 text-sm">
      {!authorization ? (
        <fieldset disabled={busy}>
          <AdminAccess onContinue={login} />
        </fieldset>
      ) : (
        <form onSubmit={upload}>
          <fieldset
            disabled={busy}
            className="grid min-w-0 gap-4 sm:grid-cols-2"
          >
            <label htmlFor="catalog-brand">
              Marca
              <Input id="catalog-brand" name="brand" required maxLength={100} />
            </label>
            <label htmlFor="catalog-edition">
              Edição
              <Input
                id="catalog-edition"
                name="edition"
                required
                maxLength={100}
              />
            </label>
            <label htmlFor="catalog-source_url">
              URL de origem
              <Input
                id="catalog-source_url"
                name="source_url"
                type="url"
                required
                maxLength={2048}
                placeholder="https://…"
              />
            </label>
            <label htmlFor="catalog-file">
              Arquivo PDF (até 200 MiB)
              <Input
                id="catalog-file"
                name="file"
                type="file"
                required
                accept=".pdf,application/pdf"
              />
            </label>
            <Button type="submit" className="sm:justify-self-start">
              Enviar catálogo
            </Button>
          </fieldset>
        </form>
      )}
      {error && (
        <p role="alert" className="text-destructive">
          {error}
        </p>
      )}
      <p role="status" className="wrap-anywhere">
        {busy ? "Aguarde…" : message}
      </p>
      {catalogs && (
        <section>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="font-medium">Envios recentes</h3>
            <Button
              type="button"
              variant="outline"
              disabled={busy}
              onClick={() => refresh(authorization)}
            >
              Atualizar lista
            </Button>
          </div>
          {!catalogs.length && <p>Nenhum catálogo enviado.</p>}
          <ul className="max-h-80 divide-y overflow-auto">
            {catalogs.map((item) => (
              <li
                key={item.id}
                className="flex flex-wrap items-center justify-between gap-2 py-3"
              >
                <div className="min-w-0 wrap-anywhere">
                  <p>
                    {item.brand} — {item.edition}
                  </p>
                  <p className="text-muted-foreground">
                    {new Date(item.created_at).toLocaleString("pt-BR")}
                  </p>
                  {item.page_count != null && (
                    <p>
                      Páginas: {formatNumber(item.page_count)}
                      {item.pages_without_text != null &&
                        ` · Sem texto: ${formatNumber(item.pages_without_text)}`}
                    </p>
                  )}
                </div>
                <StatusBadge tone={states[item.status][1]}>
                  {states[item.status][0]}
                </StatusBadge>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
