import { expect } from "@playwright/test";

export async function navigate(page, name) {
  const link = page.getByRole("link", { name, exact: true });
  if (!(await link.isVisible())) {
    await page.getByRole("button", { name: "Alternar menu" }).click();
  }
  await link.click();
  await expect(
    page.getByRole("dialog", { name: "Menu principal" }),
  ).toBeHidden();
}
