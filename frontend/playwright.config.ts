import { defineConfig, devices } from "@playwright/test";

const baseURL = process.env.PLAYWRIGHT_BASE_URL ?? "http://127.0.0.1:5174";
const apiURL = process.env.API_URL ?? "http://localhost:8006";

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  reporter: "list",
  use: {
    baseURL,
    trace: "retain-on-failure",
    ...devices["Desktop Chrome"],
  },
  webServer: {
    command: "pnpm dev --host 127.0.0.1 --port 5174",
    url: baseURL,
    reuseExistingServer: false,
    timeout: 120_000,
    env: { ...process.env, API_URL: apiURL },
  },
});
