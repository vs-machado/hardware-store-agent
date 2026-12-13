import { useState } from "react";
import { adminAuthorization } from "../../shared/adminAuthorization.js";
import { applyInventory, ImportError, previewInventory } from "./api.js";

export function useInventoryImport() {
  const [authorization, setAuthorization] = useState("");
  const [preview, setPreview] = useState(null);
  const [applied, setApplied] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  function resetPreview() {
    setPreview(null);
    setApplied(false);
    setError("");
  }

  function enterCredentials(username, password) {
    try {
      setAuthorization(adminAuthorization(username, password));
      setError("");
    } catch {
      setError("Use as credenciais fornecidas pelo administrador.");
    }
  }

  async function run(operation, fallback) {
    if (loading) return;
    setError("");
    setLoading(true);
    try {
      await operation();
    } catch (err) {
      if (err.status === 401 || err.status === 403) {
        resetPreview();
        setAuthorization("");
      } else if (err.status === 409 || err.status === 404) {
        resetPreview();
      }
      setError(err instanceof ImportError ? err.message : fallback);
    } finally {
      setLoading(false);
    }
  }

  function selectFile(file) {
    return run(async () => {
      setPreview(await previewInventory(file, authorization));
    }, "Não foi possível gerar a prévia. Tente novamente.");
  }

  function confirmImport() {
    if (!preview || applied) return;
    return run(async () => {
      await applyInventory(preview.id, authorization);
      setApplied(true);
    }, "Não foi possível confirmar a importação. Tente novamente.");
  }

  return {
    needsCredentials: !authorization,
    preview,
    applied,
    loading,
    error,
    enterCredentials,
    selectFile,
    confirmImport,
    resetPreview,
  };
}
