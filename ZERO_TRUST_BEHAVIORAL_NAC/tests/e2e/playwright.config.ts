import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: ".",
  testMatch: "*.spec.ts",
  fullyParallel: false,
  timeout: 30_000,
  reporter: [
    ["list"],
    ["junit", { outputFile: "../../artifacts/test-reports/playwright.xml" }],
  ],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost",
    channel: process.env.PLAYWRIGHT_CHANNEL ?? "msedge",
    headless: true,
    screenshot: "only-on-failure",
    trace: "retain-on-failure",
  },
});
