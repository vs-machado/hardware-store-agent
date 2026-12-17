import { expect } from "@playwright/test";

export const products = [
  {
    code: "001024",
    name: "Fita veda rosca 18 mm × 10 m",
    price: 5.9,
    quantity: 42,
    unit: "un.",
    keyword: "veda rosca",
  },
  {
    code: "001058",
    name: "Trena 5 m × 19 mm",
    price: 29.9,
    quantity: 17,
    unit: "un.",
    keyword: "trena",
  },
  {
    code: "001109",
    name: "Chave Phillips PH2",
    price: 19.5,
    quantity: 8,
    unit: "un.",
    keyword: "phillips",
  },
  {
    code: "001207",
    name: "Bucha de nylon 8 mm",
    price: 0.48,
    quantity: 0,
    unit: "un.",
    keyword: "bucha",
  },
  {
    code: "001235",
    name: "Lixa para madeira grão 120",
    price: 3.25,
    quantity: 34,
    unit: "un.",
    keyword: "lixa",
  },
  {
    code: "001412",
    name: "Alicate universal 8 pol.",
    price: 57.9,
    quantity: 0,
    unit: "un.",
    keyword: "alicate",
  },
];

export const snapshotDate = "2026-12-08";

export function serveInventory(page) {
  return page.route("**/admin/inventory", async (route) => {
    expect(route.request().headers().authorization).toBe(
      "Basic YWRtaW46dGVzdA==",
    );
    await route.fulfill({
      json: {
        snapshot_date: snapshotDate,
        items: products.map(({ code, name, price, quantity, unit }) => ({
          code,
          name,
          price: String(price),
          quantity: String(quantity),
          unit,
          gtin: code === "001058" ? "7891000100103" : null,
        })),
      },
    });
  });
}

export async function signInToInventory(page) {
  await page.getByLabel("Usuário").fill("admin");
  await page.getByLabel("Senha").fill("test");
  await page.getByRole("button", { name: "Continuar" }).click();
}
