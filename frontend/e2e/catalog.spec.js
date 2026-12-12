import { expect, test } from "@playwright/test";

test("catalog filters, search and price ordering work together", async ({
  page,
}) => {
  await page.goto("/");
  const rows = page.getByRole("rowheader");
  await page.getByRole("tab", { name: /^Disponíveis/ }).click();
  await expect(rows).toHaveCount(4);
  const price = page.getByRole("button", { name: "Preço" });
  await price.click();
  await expect(rows.first()).toContainText("Lixa");
  await price.click();
  await expect(rows.first()).toContainText("Trena");
  await page.getByRole("searchbox").fill("001207");
  await expect(rows).toHaveCount(0);
  await page.getByRole("tab", { name: /^Indisponíveis/ }).click();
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

test("column visibility follows the layout and preserves filtered rows", async ({
  page,
  isMobile,
}) => {
  await page.goto("/");
  await page.getByRole("tab", { name: /^Disponíveis/ }).click();
  if (isMobile) {
    await expect(page.getByRole("button", { name: "Colunas" })).toBeHidden();
    await expect(page.getByRole("rowheader")).toHaveCount(4);
    const row = page.getByRole("row").filter({ hasText: "Trena" });
    await expect(row).toContainText("001058");
    await expect(row).toContainText("17 un.");
    await expect(row).toContainText("29,90");
    return;
  }
  await page.getByRole("button", { name: "Colunas" }).click();
  const prices = page.getByRole("menuitemcheckbox", { name: "Preço" });
  await prices.click();
  await expect(prices).not.toBeChecked();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("columnheader", { name: "Preço" })).toHaveCount(
    0,
  );
  await expect(page.getByRole("rowheader")).toHaveCount(4);
  await page.getByRole("button", { name: "Colunas" }).click();
  await prices.click();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("columnheader", { name: "Preço" })).toBeVisible();
});
