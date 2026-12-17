import { expect, test } from "@playwright/test";
import { navigate } from "./navigation.js";

const workbook = {
  name: "balanço da loja.xls",
  mimeType: "application/vnd.ms-excel",
  buffer: Buffer.from("synthetic workbook placeholder"),
};

test.beforeEach(async ({ page }) => {
  await page.goto("/");
  await navigate(page, "Importar");
  await page.getByLabel("Usuário").fill("demo");
  await page.getByLabel("Senha").fill("example");
  await page.getByRole("button", { name: "Continuar" }).click();
  await page.route("**/admin/imports/preview?*", async (route) => {
    const request = route.request();
    expect(request.method()).toBe("POST");
    expect(new URL(request.url()).searchParams.get("filename")).toBe(
      workbook.name,
    );
    expect(request.headers().authorization).toMatch(/^Basic /);
    await route.fulfill({
      json: {
        import_run_id: 27,
        counts: {
          new: 10,
          updated: 15,
          missing: 2,
          zero_quantity: 3,
          negative_quantity: 1,
        },
      },
    });
  });
});

test("the preview requires explicit confirmation before sending an apply request", async ({
  page,
}) => {
  const file = page.getByLabel("Escolher planilha");
  await file.setInputFiles({ ...workbook, name: "partial.xlsx" });
  await expect(page.getByRole("alert")).toContainText("formato .xls");
  let applyCalls = 0;
  await page.route("**/admin/imports/27/apply", async (route) => {
    applyCalls++;
    expect(route.request().postDataJSON()).toEqual({ confirmed: true });
    await route.fulfill({ json: { id: 27, status: "applied" } });
  });
  await file.setInputFiles(workbook);
  await expect(page.getByText(workbook.name)).toBeVisible();
  const apply = page.getByRole("button", { name: "Aplicar estoque" });
  await expect(apply).toBeDisabled();
  expect(applyCalls).toBe(0);
  await page.getByRole("checkbox").check();
  await apply.click();
  await expect(
    page.getByRole("heading", { name: "Estoque atualizado" }),
  ).toBeVisible();
  expect(applyCalls).toBe(1);
});

test("a stale preview must be uploaded and confirmed again", async ({
  page,
}) => {
  await page.route("**/admin/imports/27/apply", (route) =>
    route.fulfill({ status: 409 }),
  );
  const file = page.getByLabel("Escolher planilha");
  await file.setInputFiles(workbook);
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Aplicar estoque" }).click();
  await expect(page.getByRole("alert")).toContainText("não está mais válida");
  await file.setInputFiles(workbook);
  await expect(page.getByRole("checkbox")).not.toBeChecked();
  await expect(
    page.getByRole("button", { name: "Aplicar estoque" }),
  ).toBeDisabled();
});
