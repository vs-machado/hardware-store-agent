import { expect, test } from "@playwright/test";
import { navigate } from "./navigation.js";

async function filterByStatus(page, name) {
  await page.getByRole("combobox", { name: "Situação" }).click();
  await page.getByRole("option", { name, exact: true }).click();
}

test("distinguishes uncertain evidence from confirmed matches", async ({
  page,
}) => {
  await page.goto("/");
  await navigate(page, "Enriquecimento");
  await expect(page.getByText(/Dados simulados/)).toBeVisible();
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

test("queues a failed product and updates the filtered list", async ({
  page,
}) => {
  await page.goto("/#enriquecimento");
  await filterByStatus(page, "Falha");
  await page.getByRole("searchbox").fill("001109");
  await expect(page.getByText("Tempo de consulta esgotado.")).toBeVisible();
  await page.getByRole("button", { name: "Reprocessar" }).click();
  await expect(page.getByText(/001109 enviado/)).toBeVisible();
  await expect(page.getByText(/Nenhum produto/)).toBeVisible();
  await filterByStatus(page, "Pendente");
  await expect(page.getByText("Aguardando análise")).toBeVisible();
  await expect(page.getByText("Pendente · 2")).toBeVisible();
});

test("evidence and retry controls fit the table without horizontal scrolling", async ({
  page,
}) => {
  await page.goto("/#enriquecimento");
  await filterByStatus(page, "Candidato incerto");
  await expect(
    page.getByRole("button", { name: "Ver evidências" }),
  ).toBeVisible();
  const table = page.getByRole("table");
  await expect(
    table.getByRole("button", { name: "Reprocessar" }),
  ).toBeVisible();
  expect(
    await table.evaluate(
      (element) => element.scrollWidth <= element.parentElement.clientWidth,
    ),
  ).toBe(true);
});

test("product status badges stay aligned and fit their labels", async ({
  page,
}) => {
  const sizes = [];
  for (const hash of ["estoque", "enriquecimento"]) {
    await page.goto(`/#${hash}`);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(
      hash === "estoque" ? "Catálogo de estoque" : "Enriquecimento de produtos",
    );
    const badges = page.locator('tbody [data-slot="badge"]');
    await expect(badges).toHaveCount(6);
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
