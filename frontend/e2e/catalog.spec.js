import { expect, test } from "@playwright/test";

test("catalog filters, search and price ordering work together", async ({
  page,
}) => {
  await page.goto("/");
  const rows = page.getByRole("rowheader");
  await page.getByRole("button", { name: /^Disponíveis/ }).click();
  await expect(rows).toHaveCount(4);
  const price = page.getByRole("button", { name: "Preço" });
  await price.click();
  await expect(rows.first()).toContainText("Lixa");
  await price.click();
  await expect(rows.first()).toContainText("Trena");
  await page.getByRole("searchbox").fill("001207");
  await expect(rows).toHaveCount(0);
  await page.getByRole("button", { name: /^Indisponíveis/ }).click();
  await expect(rows).toHaveCount(1);
  await expect(rows).toContainText("Bucha");
  await page.getByRole("searchbox").fill("trena");
  await page.getByRole("button", { name: "Limpar filtros" }).click();
  await expect(rows).toHaveCount(6);
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});
