const maxFileBytes = 10 * 1024 * 1024;
const sizeError = "Selecione uma planilha de até 10 MiB.";

export class ImportError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

export function adminAuthorization(username, password) {
  return `Basic ${btoa(`${username}:${password}`)}`;
}

async function postImport(path, authorization, body, contentType) {
  const response = await fetch(`/admin/imports/${path}`, {
    method: "POST",
    headers: { Authorization: authorization, "Content-Type": contentType },
    body,
  });
  if (response.status === 401 || response.status === 403) {
    throw new ImportError(
      "Entre com credenciais de administrador.",
      response.status,
    );
  }
  return response;
}

export async function previewInventory(file, authorization) {
  if (!file.name.toLowerCase().endsWith(".xls"))
    throw new ImportError("Selecione uma planilha no formato .xls.");
  if (!file.size) throw new ImportError("O arquivo selecionado está vazio.");
  if (file.size > maxFileBytes) throw new ImportError(sizeError);

  const query = new URLSearchParams({ filename: file.name });
  const response = await postImport(
    `preview?${query}`,
    authorization,
    file,
    "application/vnd.ms-excel",
  );
  if (response.status === 413) throw new ImportError(sizeError);
  if (response.status === 422)
    throw new ImportError(
      "A planilha é inválida. Confira as colunas e os dados do estoque.",
    );
  if (!response.ok)
    throw new ImportError(
      "Não foi possível consultar o catálogo. Tente novamente.",
    );
  const { import_run_id: id, counts } = await response.json();
  return { id, counts, fileName: file.name };
}

export async function applyInventory(id, authorization) {
  const response = await postImport(
    `${id}/apply`,
    authorization,
    JSON.stringify({ confirmed: true }),
    "application/json",
  );
  if (response.status === 404 || response.status === 409) {
    throw new ImportError(
      "A prévia não está mais válida. Selecione a planilha novamente.",
      response.status,
    );
  }
  if (!response.ok || (await response.json()).status !== "applied") {
    throw new ImportError(
      "Não foi possível confirmar a importação. Tente novamente.",
    );
  }
}
