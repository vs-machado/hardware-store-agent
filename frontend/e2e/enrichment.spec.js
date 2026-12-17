import { expect, test } from "@playwright/test";
import {
  products,
  serveInventory,
  signInToInventory,
} from "./inventoryFixture.js";
import { navigate } from "./navigation.js";

const endpoint = "**/admin/enrichment";
const response = {
  counts: { pending: 2, failed: 1, candidate: 1, confirmed: 2 },
  items: [
    {
      code: "001058",
      name: "Trena",
      status: "candidate",
      source: "Fornecedor",
      excerpt: "Sem informação sobre a largura da fita.",
    },
    {
      code: "001109",
      name: "Martelo",
      status: "failed",
      source: "Fornecedor",
      error: "Tempo de consulta esgotado.",
    },
    {
      code: "001235",
      name: "Lixa para madeira grão 120",
      status: "confirmed",
      excerpt: "Folha abrasiva",
    },
    { code: "001412", name: "Fita", status: "pending" },
  ].map((item) => ({ source: null, excerpt: null, error: null, ...item })),
};

async function signIn(page) {
  await page.getByLabel("Usuário").fill("admin");
  await page.getByLabel("Senha").fill("teste");
  await page.getByRole("button", { name: "Continuar" }).click();
}

test.beforeEach(async ({ page }) => {
  await page.route(endpoint, (route) => {
    expect(route.request().method()).toBe("GET");
    expect(route.request().headers().authorization).toBe(
      "Basic YWRtaW46dGVzdGU=",
    );
    return route.fulfill({ json: response });
  });
});

async function filterByStatus(page, name) {
  await page.getByRole("combobox", { name: "Situação" }).click();
  await page.getByRole("option", { name, exact: true }).click();
}

test("distinguishes uncertain evidence from confirmed matches", async ({
  page,
}) => {
  await page.goto("/");
  await navigate(page, "Enriquecimento");
  await signIn(page);
  await expect(page.getByText("3 de 6 produtos analisados")).toBeVisible();
  await filterByStatus(page, "Candidato incerto");
  await page.getByRole("button", { name: "Ver evidências" }).click();
  await expect(page.getByText("Correspondência não confirmada.")).toBeVisible();
  await expect(page.getByText(/largura da fita/)).toBeVisible();
  await page
    .getByRole("dialog", { name: "Evidências do produto" })
    .getByRole("button", { name: "Fechar" })
    .click();
  await filterByStatus(page, "Confirmado");
  await expect(page.getByText(/atributos ainda são provisórios/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Reprocessar" })).toHaveCount(
    0,
  );
  await page.getByRole("searchbox").fill("grao");
  await expect(page.getByText(/Lixa para madeira/)).toBeVisible();
  await expect(page.getByText("Ver evidências")).toHaveCount(1);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});

test("shows failures and pending products without retry actions", async ({
  page,
}) => {
  await page.goto("/#enriquecimento");
  await signIn(page);
  await filterByStatus(page, "Falha");
  await page.getByRole("searchbox").fill("001109");
  await expect(page.getByText("Tempo de consulta esgotado.")).toBeVisible();
  await expect(page.getByText("Reprocessar")).toHaveCount(0);
  await page.getByRole("searchbox").clear();
  await filterByStatus(page, "Pendente");
  await expect(page.getByText("Aguardando análise")).toBeVisible();
  await expect(page.getByText("Pendente · 2")).toBeVisible();
});

test("evidence controls fit the table without horizontal scrolling", async ({
  page,
}) => {
  await page.goto("/#enriquecimento");
  await signIn(page);
  await filterByStatus(page, "Candidato incerto");
  await expect(
    page.getByRole("button", { name: "Ver evidências" }),
  ).toBeVisible();
  const table = page.getByRole("table");
  expect(
    await table.evaluate(
      (element) => element.scrollWidth <= element.parentElement.clientWidth,
    ),
  ).toBe(true);
});

test("product status badges stay aligned and fit their labels", async ({
  page,
}) => {
  await serveInventory(page);
  const sizes = [];
  for (const hash of ["estoque", "enriquecimento"]) {
    await page.goto(`/#${hash}`);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(
      hash === "estoque" ? "Catálogo de estoque" : "Enriquecimento de produtos",
    );
    if (hash === "enriquecimento") await signIn(page);
    else await signInToInventory(page);
    const badges = page.locator('tbody [data-slot="badge"]');
    await expect(badges).toHaveCount(
      hash === "estoque" ? products.length : response.items.length,
    );
    sizes.push(
      ...(await badges.evaluateAll((elements) =>
        elements.map((badge) => ({
          width: badge.offsetWidth,
          height: badge.offsetHeight,
          fits:
            badge.scrollWidth <= badge.clientWidth &&
            badge.scrollHeight <= badge.clientHeight,
        })),
      )),
    );
  }
  for (const size of sizes) expect(size).toEqual({ ...sizes[0], fits: true });
});

test("validates and uploads a PDF with admin credentials and tracks processing", async ({
  page,
}) => {
  const metadata = {
    brand: "Aço & Cia",
    edition: "2026",
    source_url: "https://example.org/a?b=1&c=2",
  };
  const file = {
    name: "catalogo.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.from("%PDF-1.7"),
  };
  const item = {
    ...metadata,
    id: 1,
    status: "pending",
    created_at: "2026-01-01T12:00:00Z",
  };
  let sent = false;
  await page.route("**/admin/catalogs**", async (route) => {
    const req = route.request();
    expect(req.headers().authorization).toBe(`Basic ${btoa("admin:teste")}`);
    if (req.method() === "POST") {
      expect(Object.fromEntries(new URL(req.url()).searchParams)).toEqual(
        metadata,
      );
      expect(req.headers()["content-type"]).toBe("application/pdf");
      expect(req.postDataBuffer()).toEqual(file.buffer);
      sent = true;
      return route.fulfill({ status: 202, json: item });
    }
    return route.fulfill({
      json: sent
        ? [{ ...item, status: "ready", page_count: 12, pages_without_text: 2 }]
        : [],
    });
  });
  await page.goto("/#enriquecimento");
  await page.getByText(/Catálogos PDF/).click();
  await page.locator("details").getByLabel("Usuário").fill("admin");
  await page.locator("details").getByLabel("Senha").fill("teste");
  await page.locator("details").getByText("Continuar").click();
  await page.getByLabel("Marca", { exact: true }).fill(metadata.brand);
  await page.getByLabel("Edição").fill(metadata.edition);
  await page.getByLabel("URL de origem").fill("ftp://example.org");
  await page.getByLabel(/Arquivo PDF/).setInputFiles(file);
  await page.getByText("Enviar catálogo").click();
  await expect(page.getByRole("alert")).toContainText("HTTP ou HTTPS");
  expect(sent).toBe(false);
  await page.getByLabel("URL de origem").fill(metadata.source_url);
  await page.getByText("Enviar catálogo").click();
  await expect(page.locator("details").getByText("Pendente")).toBeVisible();
  await expect(page.getByText("Páginas: 12 · Sem texto: 2")).toBeVisible({
    timeout: 10000,
  });
});

test("allows another sign-in after rejected credentials", async ({ page }) => {
  await page.route(endpoint, (route) => route.fulfill({ status: 401 }), {
    times: 1,
  });
  await page.goto("/#enriquecimento");
  await signIn(page);
  await expect(page.getByRole("alert")).toContainText("credenciais");
  await signIn(page);
  await expect(page.getByText("3 de 6 produtos analisados")).toBeVisible();
});

test("shows an empty catalog with zero progress", async ({ page }) => {
  await page.route(endpoint, (route) =>
    route.fulfill({
      json: {
        items: [],
        counts: { pending: 0, failed: 0, candidate: 0, confirmed: 0 },
      },
    }),
  );
  await page.goto("/#enriquecimento");
  await signIn(page);
  await expect(page.getByText("0 de 0 produtos analisados")).toBeVisible();
  await expect(page.getByText("Nenhum produto cadastrado.")).toBeVisible();
});

test("reports an unavailable service without displaying demo products", async ({
  page,
}) => {
  await page.route(endpoint, (route) => route.fulfill({ status: 503 }));
  await page.goto("/#enriquecimento");
  await signIn(page);
  await expect(page.getByRole("alert")).toContainText(
    "Não foi possível carregar os produtos",
  );
  await expect(page.getByRole("table")).toHaveCount(0);
  await expect(page.getByLabel("Senha")).toHaveValue("");
});
