import { FileSpreadsheet } from "lucide-react";
import { Button } from "../../shared/ui/Button.jsx";

export function WorkbookPicker({ onSelect, loading, invalid }) {
  function select(event) {
    const file = event.currentTarget.files?.[0];
    event.currentTarget.value = "";
    if (file) onSelect(file);
  }

  return (
    <>
      <h2 id="step-title">Selecione a planilha</h2>
      <p id="file-help" className="mt-1 text-sm text-muted">
        Use o balanço completo de uma única loja. A prévia não altera o estoque.
      </p>
      <div className="relative mt-5 rounded-xl border border-dashed border-slate-400 bg-soft px-3 py-8 text-center focus-within:ring-2 focus-within:ring-accent hover:border-accent">
        <FileSpreadsheet
          size={32}
          strokeWidth={1.6}
          className="mx-auto mb-3.5 text-accent"
        />
        <Button asChild>
          <label htmlFor="inventory-file" className="cursor-pointer">
            Escolher planilha
          </label>
        </Button>
        <p id="file-limit" className="mt-2 text-sm text-muted">
          Arquivo .xls de até 10 MiB
        </p>
        <input
          id="inventory-file"
          type="file"
          accept=".xls"
          className="absolute inset-0 size-full cursor-pointer opacity-0 disabled:cursor-wait"
          disabled={loading}
          aria-describedby="file-help file-limit"
          aria-invalid={invalid}
          onChange={select}
        />
        {loading && <p role="status">Gerando a prévia do estoque…</p>}
      </div>
    </>
  );
}
