import { defineConfig } from "@playwright/test";

const baseURL = "http://127.0.0.1:5198";

export default defineConfig({
  testDir: "e2e",
  outputDir: "../.worktools/playwright",
  webServer: {
    command: "vite preview --host 127.0.0.1 --port 5198 --strictPort",
    url: baseURL,
  },
  use: {
    baseURL,
    locale: "pt-BR",
    launchOptions: { executablePath: process.env.CHROMIUM_PATH },
  },
  projects: [
    { name: "desktop", use: { viewport: { width: 1360, height: 820 } } },
    {
      name: "mobile",
      use: {
        viewport: { width: 390, height: 740 },
        isMobile: true,
        hasTouch: true,
      },
    },
  ],
});
