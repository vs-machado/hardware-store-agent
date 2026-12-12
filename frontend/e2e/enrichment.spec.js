import { expect, test } from "@playwright/test";

test("distinguishes uncertain evidence from confirmed matches", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Enriquecimento" }).click();
  await expect(page.getByText(/Dados simulados/)).toBeVisible();
  await expect(page.getByText("3 de 6 produtos analisados")).toBeVisible();
  await page.getByLabel("Situação").selectOption("candidate");
  await page.getByText("Ver evidências").click();
  await expect(page.getByText("Correspondência não confirmada.")).toBeVisible();
  await expect(page.getByText(/largura da fita/)).toBeVisible();
  await page.getByLabel("Situação").selectOption("confirmed");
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
  await page.getByLabel("Situação").selectOption("failed");
  await page.getByRole("searchbox").fill("001109");
  await expect(page.getByText("Tempo de consulta esgotado.")).toBeVisible();
  await page.getByRole("button", { name: "Reprocessar" }).click();
  await expect(page.getByText(/001109 enviado/)).toBeVisible();
  await expect(page.getByText(/Nenhum produto/)).toBeVisible();
  await page.getByLabel("Situação").selectOption("pending");
  await expect(page.getByText("Aguardando análise")).toBeVisible();
  await expect(page.getByText("Pendente · 2")).toBeVisible();
});
