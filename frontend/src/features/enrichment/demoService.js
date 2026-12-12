import { products } from "../../shared/demoInventory.js";

const results = {
  "001024": {
    status: "confirmed",
    source: "Ficha técnica do fabricante",
    excerpt:
      "Fita de PTFE para vedação de roscas, largura de 18 mm e comprimento de 10 m.",
  },
  "001058": {
    status: "candidate",
    source: "Catálogo do fornecedor",
    excerpt: "Trena de aço de 5 m. A largura da fita não foi informada.",
  },
  "001109": { status: "failed", error: "Tempo de consulta esgotado." },
  "001235": {
    status: "confirmed",
    source: "Catálogo do fabricante",
    excerpt: "Folha abrasiva para madeira, grão 120.",
  },
  "001412": { status: "failed", error: "Fonte indisponível." },
};

let rows = products.map(({ code, name }) => ({
  code,
  name,
  ...(results[code] ?? { status: "pending" }),
}));

// Keep simulated retries across navigation until the browser reloads.
export const demoService = {
  async list() {
    return rows;
  },
  async retry(code) {
    rows = rows.map((row) =>
      row.code === code ? { code, name: row.name, status: "pending" } : row,
    );
    return rows.find((row) => row.code === code);
  },
};
