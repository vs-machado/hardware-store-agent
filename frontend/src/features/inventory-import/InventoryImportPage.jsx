import { ArrowLeft, CheckCircle2 } from "lucide-react";
import { useEffect, useRef } from "react";
import { Button } from "@/components/ui/button";
import { AdminAccess } from "../../shared/AdminAccess.jsx";
import { ImportReview } from "./ImportReview.jsx";
import { useInventoryImport } from "./useInventoryImport.js";
import { WorkbookPicker } from "./WorkbookPicker.jsx";

const steps = ["Selecionar", "Revisar", "Concluir"];

export function InventoryImportPage() {
  const {
    needsCredentials,
    preview,
    applied,
    loading,
    error,
    enterCredentials,
    selectFile,
    confirmImport,
    resetPreview,
  } = useInventoryImport();
  const stepIndex = applied ? 2 : preview ? 1 : 0;
  const panel = useRef(null);
  useEffect(() => {
    if (stepIndex > 0) panel.current.focus();
  }, [stepIndex]);

  return (
    <main className="mx-auto my-9 w-full min-w-0 max-w-3xl px-4">
      <a
        href="#estoque"
        className="mb-6 inline-flex items-center gap-1.5 text-sm text-foreground hover:underline"
      >
        <ArrowLeft size={16} /> Voltar ao catálogo
      </a>
      <h1>Importar estoque</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        Confira as diferenças entre a planilha e o catálogo antes de atualizar o
        estoque.
      </p>
      <ol
        className="mt-8 mb-4 flex flex-wrap gap-2 text-xs text-muted-foreground sm:gap-4 sm:text-sm"
        aria-label="Etapas da importação"
      >
        {steps.map((step, index) => (
          <li
            className="group flex items-center gap-2 aria-[current=step]:font-medium aria-[current=step]:text-foreground"
            key={step}
            aria-current={index === stepIndex ? "step" : undefined}
          >
            <span
              className="grid size-6 place-items-center rounded-full bg-muted/60 text-xs group-aria-[current=step]:bg-primary group-aria-[current=step]:text-white"
              aria-hidden="true"
            >
              {index + 1}
            </span>
            {step}
            {index < steps.length - 1 && (
              <span className="ml-2 hidden h-px w-8 bg-border sm:block" />
            )}
          </li>
        ))}
      </ol>
      <section
        className="panel p-5 sm:p-8"
        ref={panel}
        tabIndex={-1}
        aria-labelledby="step-title"
      >
        {needsCredentials && <AdminAccess onContinue={enterCredentials} />}
        {!needsCredentials && !preview && (
          <WorkbookPicker
            onSelect={selectFile}
            loading={loading}
            invalid={Boolean(error)}
          />
        )}
        {preview && !applied && (
          <ImportReview
            preview={preview}
            loading={loading}
            onConfirm={confirmImport}
            onReset={resetPreview}
          />
        )}
        {applied && (
          <>
            <CheckCircle2 className="mb-3 text-green-700" />
            <h2 id="step-title">Estoque atualizado</h2>
            <p className="mt-1 mb-5 text-sm text-muted-foreground">
              Importação nº {preview.id} concluída.
            </p>
            <Button type="button" onClick={resetPreview}>
              Nova importação
            </Button>
          </>
        )}
        {error && (
          <p role="alert" className="mt-4 text-sm text-red-800">
            {error}
          </p>
        )}
      </section>
    </main>
  );
}
