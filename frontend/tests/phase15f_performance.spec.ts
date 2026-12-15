import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const PASSWORD = "Phase13HBrowserTest123";
const root = path.resolve(__dirname, "../..");

async function signIn(page: Page, email: string, destination: RegExp) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(destination, { timeout: 30_000 });
}

async function ensureAccount(page: Page, role: "candidate" | "employer", email: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  if (new URL(page.url()).pathname === `/${role}`) return;
  await page.goto(`/register/${role}`);
  await page.getByLabel("Email").fill(email);
  if (role === "candidate") await page.getByLabel(/Display name/).fill("Fictional Timing Candidate");
  else await page.getByLabel("Organization name").fill("Fictional Timing Labs");
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByLabel("Confirm password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  for (let attempt = 0; attempt < 3; attempt += 1) {
    if (new URL(page.url()).pathname === `/${role}`) return;
    await page.goto("/login");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
    await page.getByRole("button", { name: "Sign in" }).click();
    if (new URL(page.url()).pathname === `/${role}`) return;
    await page.waitForTimeout(500);
  }
  throw new Error(`Fictional ${role} account could not be established for timing evidence.`);
}

async function measure(page: Page, label: string, route: string, heading: RegExp) {
  await page.goto(route);
  await expect(page.getByRole("heading", { name: heading }).first()).toBeVisible({ timeout: 60_000 });
  return page.evaluate((surface) => {
    const navigation = performance.getEntriesByType("navigation")[0] as PerformanceNavigationTiming | undefined;
    const paint = performance.getEntriesByType("paint").find((entry) => entry.name === "first-contentful-paint");
    return {
      surface,
      route: window.location.pathname,
      available: Boolean(navigation),
      dom_content_loaded_ms: navigation ? Math.round(navigation.domContentLoadedEventEnd) : null,
      load_event_ms: navigation ? Math.round(navigation.loadEventEnd) : null,
      response_ms: navigation ? Math.round(navigation.responseEnd - navigation.requestStart) : null,
      transfer_size_bytes: navigation?.transferSize ?? null,
      first_contentful_paint_ms: paint ? Math.round(paint.startTime) : null,
    };
  }, label);
}

test("Phase 15F local navigation timing evidence", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  const measurements = [];
  measurements.push(await measure(page, "landing", "/", /Beyond the resume/i));
  measurements.push(await measure(page, "login", "/login", /Welcome back/i));
  await ensureAccount(page, "candidate", "phase13h-candidate@example.com");
  measurements.push(await measure(page, "candidate-overview", "/candidate", /Candidate overview/i));
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await expect(page).toHaveURL(/\/login(?:\?.*)?$/);
  await ensureAccount(page, "employer", "phase13h-employer@example.com");
  measurements.push(await measure(page, "employer-overview", "/employer", /Recruitment overview/i));
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await expect(page).toHaveURL(/\/login(?:\?.*)?$/);
  await signIn(page, "phase13h-admin@example.com", /\/admin$/);
  measurements.push(await measure(page, "administrator-overview", "/admin", /System overview/i));
  fs.writeFileSync(path.join(root, "frontend", "test-results", "phase15f-performance.json"), JSON.stringify({ generated_at: new Date().toISOString(), browser: "Chromium", viewport: { width: 1440, height: 900 }, measurements }, null, 2), "utf8");
});
