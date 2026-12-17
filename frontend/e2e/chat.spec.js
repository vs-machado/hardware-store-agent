import { expect, test } from "@playwright/test";
import { findDemoProducts } from "./demoSearch.js";
import { snapshotDate } from "./inventoryFixture.js";
import { navigate } from "./navigation.js";

async function historyList(page) {
  const open = page.getByRole("button", { name: "Histórico", exact: true });
  if (await open.isVisible()) {
    await open.click();
    return page.getByRole("dialog");
  }
  return page.getByRole("complementary");
}

test.beforeEach(async ({ page }) => {
  await page.route("**/api/chat", async (route) => {
    const { question } = route.request().postDataJSON();
    const products = findDemoProducts(question).map(
      ({ code, name, price, quantity, unit }) => ({
        code,
        name,
        price: String(price),
        quantity: String(quantity),
        unit,
      }),
    );
    await route.fulfill({
      json: {
        action: products.length ? "show" : "no_match",
        answer: products.length ? "Encontrei no estoque." : "Não encontrei.",
        products,
        snapshot_date: snapshotDate,
      },
    });
  });
  await page.goto("/");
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
  await navigate(page, "Estoque");
  await navigate(page, "Chat");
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
    await expect(log.getByText("Encontrei no estoque.")).toHaveCount(i + 1);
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
  const log = page.getByRole("log");
  const questions = [
    "Tem bucha de nylon 8 mm?",
    "001412",
    "1001058",
    "Tem rejunte?",
  ];
  for (const [index, text] of questions.entries()) {
    await field.fill(text);
    await field.press("Enter");
    await expect(log.getByText(/Não encontrei/)).toHaveCount(index + 1);
  }
  await expect(log.getByRole("listitem")).toHaveCount(0);
});

test("the chat retries the same turn and sends successful turns as history", async ({
  page,
}) => {
  const requests = [];
  await page.route("**/api/chat", async (route) => {
    const request = route.request();
    requests.push(request.postDataJSON());
    if (!request.headers().authorization) {
      await route.fulfill({
        status: 401,
        headers: { "WWW-Authenticate": "Basic" },
      });
    } else if (requests.length === 2) {
      await route.fulfill({ status: 503 });
    } else {
      await route.fulfill({
        json: {
          action: "clarify",
          answer: "Qual é a medida?",
          products: [],
          snapshot_date: null,
        },
      });
    }
  });

  const field = page.getByLabel("Sua pergunta");
  await field.fill("Tem trena?");
  await field.press("Enter");
  await page.getByLabel("Usuário", { exact: true }).fill("seller");
  await page.getByLabel("Senha", { exact: true }).fill("demo");
  await page.getByRole("button", { name: "Entrar e consultar" }).click();
  await expect(page.getByRole("alert")).toContainText(
    "temporariamente indisponível",
  );
  await page.getByRole("button", { name: "Tentar novamente" }).click();
  const log = page.getByRole("log");
  await expect(log.getByText("Qual é a medida?")).toBeVisible();
  await expect(log.getByRole("heading", { name: "Tem trena?" })).toHaveCount(1);
  await expect(log.getByRole("listitem")).toHaveCount(0);
  await field.fill("5 m");
  await field.press("Enter");
  await expect(log.getByText("Qual é a medida?")).toHaveCount(2);
  expect(requests).toEqual([
    { question: "Tem trena?", history: [] },
    { question: "Tem trena?", history: [] },
    { question: "Tem trena?", history: [] },
    {
      question: "5 m",
      history: [{ question: "Tem trena?", answer: "Qual é a medida?" }],
    },
  ]);
});
