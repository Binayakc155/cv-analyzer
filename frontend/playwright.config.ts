import { defineConfig, devices } from "@playwright/test";
import path from "node:path";
import { phase13hPorts } from "./tests/phase13h-ports";

// Freeze the run's port offset before Playwright starts global setup or workers.
// Worker PIDs differ, so deriving the offset independently would make baseURL drift.
if (!process.env.PHASE13H_PORT_OFFSET) process.env.PHASE13H_PORT_OFFSET = String(process.pid % 1000);
const ports = phase13hPorts();

export default defineConfig({
  testDir: "./tests",
  fullyParallel: false,
  workers: 1,
  timeout: 120_000,
  expect: { timeout: 20_000 },
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"], ["json", { outputFile: "test-results/phase13h-playwright.json" }]],
  globalSetup: require.resolve("./tests/global-setup"),
  globalTeardown: require.resolve("./tests/global-teardown"),
  use: {
    baseURL: `http://127.0.0.1:${ports.frontendPort}`,
    colorScheme: "light",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
    actionTimeout: 30_000,
    navigationTimeout: 60_000,
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
  ],
});
