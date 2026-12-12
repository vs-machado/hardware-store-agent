import { expect, test } from "@playwright/test";

async function historyList(page) {
  const open = page.getByRole("button", { name: "Histórico", exact: true });
  if (await open.isVisible()) {
    await open.click();
    return page.getByRole("dialog");
  }
  return page.getByRole("complementary");
}

test.beforeEach(async ({ page }) => {
  await page.goto("/#chat");
});

test("new chats appear immediately and keep separate histories", async ({
  page,
}) => {
  const start = page.getByRole("button", { name: "Nova conversa" });
  const log = page.getByRole("log");
  const first = "Vocês têm trena de 5 m?";
  await page.getByRole("button", { name: first }).click();
  await expect(log).toContainText("001058");
  await expect(log).toContainText("R$ 29,90");
  await expect(log).toContainText("17 un.");
  await expect(log).toContainText("08/12/2026");
  await start.click();
  await expect(log).toBeHidden();
  const list = await historyList(page);
  await expect(list.getByRole("listitem")).toHaveCount(2);
  const blank = list.getByRole("button", { name: "Conversa sem título" });
  await expect(blank).toHaveAttribute("aria-current", "true");
  await blank.click();
  await page.getByLabel("Sua pergunta").fill("Quanto custa 001024?");
  await page.getByRole("button", { name: "Enviar" }).click();
  await expect(log).toContainText("R$ 5,90");
  await expect(log).not.toContainText("001058");
  await page.getByRole("link", { name: "Estoque" }).click();
  await page.getByRole("link", { name: "Chat" }).click();
  await expect(log).toBeVisible();
  const current = await historyList(page);
  await expect(current.getByRole("listitem")).toHaveCount(2);
  await current.getByRole("button", { name: first }).click();
  await expect(log).toContainText("001058");
  await expect(log).not.toContainText("001024");
});

test("messages move up, the composer stays visible and earlier messages remain reachable", async ({
  page,
}) => {
  const field = page.getByLabel("Sua pergunta");
  const submit = page.getByRole("button", { name: "Enviar" });
  const log = page.getByRole("log");
  await field.fill("   ");
  await expect(submit).toBeDisabled();
  await field.fill("Trena");
  await field.press("Shift+Enter");
  await expect(field).toHaveValue("Trena\n");
  await field.press("Enter");
  const first = log.getByRole("heading", { name: "Trena", exact: true });
  await expect(first).toBeInViewport();
  const composerY = (await field.boundingBox()).y;
  for (let i = 1; i <= 12; i++) {
    await field.fill(`Pergunta ${i}: preço de 001235?`);
    await field.press("Enter");
  }
  await expect(first).not.toBeInViewport();
  const last = log
    .getByRole("heading", { name: "Lixa para madeira grão 120" })
    .last();
  await expect(last).toBeInViewport();
  await expect(submit).toBeInViewport({ ratio: 1 });
  expect((await field.boundingBox()).y).toBeCloseTo(composerY, 0);
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
  await log.focus();
  await log.press("Home");
  await expect(first).toBeInViewport();
  await page.getByRole("button", { name: "Ir para a última mensagem" }).click();
  await expect(last).toBeInViewport();
  await field.fill("x".repeat(500));
  await submit.click();
  await expect(log.getByText(/Não encontrei/)).toBeInViewport();
  expect(await log.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(
    true,
  );
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBe(true);
});

test("unknown and unavailable items produce no product cards", async ({
  page,
}) => {
  const field = page.getByLabel("Sua pergunta");
  for (const text of [
    "Tem bucha de nylon 8 mm?",
    "001412",
    "1001058",
    "Tem rejunte?",
  ]) {
    await field.fill(text);
    await field.press("Enter");
  }
  const log = page.getByRole("log");
  await expect(log.getByText(/Não encontrei/)).toHaveCount(4);
  await expect(log.getByRole("listitem")).toHaveCount(0);
});
