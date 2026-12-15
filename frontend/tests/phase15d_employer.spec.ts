import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const PASSWORD = "Phase13HBrowserTest123";
const EMPLOYER_EMAIL = "phase13h-employer@example.com";
const projectRoot = path.resolve(__dirname, "../..");
const screenshotDirectory = path.resolve(projectRoot, process.env.PHASE15D_SCREENSHOT_DIR ?? "samples/screenshots/phase15d/after");

function screenshot(name: string) {
  fs.mkdirSync(screenshotDirectory, { recursive: true });
  return path.join(screenshotDirectory, name);
}

async function ensureEmployer(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(EMPLOYER_EMAIL);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  const loggedIn = await page.waitForURL((url) => /^\/employer\/?$/.test(url.pathname), { timeout: 10_000 }).then(() => true).catch(() => false);
  if (loggedIn) return;

  await page.goto("/register/employer");
  await expect(page.getByRole("heading", { name: /Create an employer account/i })).toBeVisible();
  await page.getByLabel("Email").fill(EMPLOYER_EMAIL);
  await page.getByLabel("Organization name").fill("Fictional Browser Labs");
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByLabel("Confirm password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  if (/^\/employer\/?$/.test(new URL(page.url()).pathname)) return;

  for (let attempt = 0; attempt < 3; attempt += 1) {
    await page.goto("/login");
    await page.getByLabel("Email").fill(EMPLOYER_EMAIL);
    await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
    await page.getByRole("button", { name: "Sign in" }).click();
    const signedIn = await page.waitForURL((url) => /^\/employer\/?$/.test(url.pathname), { timeout: 8_000 }).then(() => true).catch(() => false);
    if (signedIn) return;
    if (attempt < 2) await page.waitForTimeout(1_000);
  }
  throw new Error("Fictional employer fixture could not sign in after registration fallback.");
}

async function assertNoOverflow(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
}

async function assertAccessibleControls(page: Page) {
  const unlabeled = await page.locator("button, input, select, textarea").evaluateAll((elements) => elements.filter((element) => {
    if (element.getAttribute("type") === "hidden") return false;
    const label = element.getAttribute("aria-label") || element.getAttribute("title");
    const id = element.getAttribute("id");
    const associated = id ? document.querySelector(`label[for="${CSS.escape(id)}"]`) : element.closest("label");
    return !label && !associated && !element.textContent?.trim();
  }).length);
  expect(unlabeled).toBe(0);
}

async function captureRoute(page: Page, route: string, heading: RegExp, file: string) {
  await page.goto(route);
  await expect(page.getByRole("heading", { name: heading }).first()).toBeVisible();
  await assertNoOverflow(page);
  await assertAccessibleControls(page);
  await page.screenshot({ path: screenshot(file), fullPage: true });
}

test("Phase 15D employer workspace acceptance captures supported routes", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await ensureEmployer(page);
  await expect(page.getByText(/Loading persisted employer metrics/i)).toHaveCount(0, { timeout: 60_000 });
  await expect(page.getByText(/persisted recruitment signals/i)).toBeVisible();
  await page.screenshot({ path: screenshot("employer-overview-desktop-light.png"), fullPage: true });

  const routes: Array<[string, RegExp, string]> = [
    ["/employer/jobs", /Job management/i, "employer-jobs-desktop-light.png"],
    ["/employer/applications", /Applications/i, "employer-applications-desktop-light.png"],
    ["/employer/ranking", /Candidate ranking/i, "employer-ranking-desktop-light.png"],
    ["/employer/review", /Authorized resume review/i, "employer-review-desktop-light.png"],
    ["/employer/analytics", /Recruitment analytics/i, "employer-analytics-desktop-light.png"],
    ["/employer/reports", /Recruitment reports/i, "employer-reports-desktop-light.png"],
    ["/employer/settings", /^Settings$/i, "employer-settings-desktop-light.png"],
  ];
  for (const [route, heading, file] of routes) await captureRoute(page, route, heading, file);

  await page.goto("/employer");
  await expect(page.getByText(/Loading persisted employer metrics/i)).toHaveCount(0, { timeout: 60_000 });
  await page.getByRole("button", { name: "Use dark theme" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.screenshot({ path: screenshot("employer-overview-desktop-dark.png"), fullPage: true });

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/employer");
  await expect(page.getByRole("heading", { name: /Recruitment overview/i })).toBeVisible();
  await expect(page.getByText(/Loading persisted employer metrics/i)).toHaveCount(0, { timeout: 60_000 });
  await assertNoOverflow(page);
  await assertAccessibleControls(page);
  await page.screenshot({ path: screenshot("employer-overview-mobile-dark.png"), fullPage: true });
  await page.getByRole("button", { name: "Open navigation" }).click();
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();
  await page.screenshot({ path: screenshot("employer-navigation-mobile-dark.png"), fullPage: true });
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Open navigation" })).toBeFocused();

  for (const width of [360, 390, 768, 1280, 1440]) {
    await page.setViewportSize({ width, height: width < 600 ? 844 : 900 });
    await page.goto("/employer");
    await expect(page.getByRole("heading", { name: /Recruitment overview/i })).toBeVisible();
    await assertNoOverflow(page);
    await assertAccessibleControls(page);
  }

  await page.getByRole("button", { name: "Sign out", exact: true }).click();
});
