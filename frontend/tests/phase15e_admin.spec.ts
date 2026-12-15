import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const PASSWORD = "Phase13HBrowserTest123";
const ADMIN_EMAIL = "phase13h-admin@example.com";
const CANDIDATE_EMAIL = "phase13h-candidate@example.com";
const root = path.resolve(__dirname, "../..");
const screenshotDirectory = process.env.PHASE15E_SCREENSHOT_DIR
  ? path.resolve(root, process.env.PHASE15E_SCREENSHOT_DIR)
  : path.join(root, "samples", "screenshots", "phase15e", "after");

function screenshot(name: string) {
  fs.mkdirSync(screenshotDirectory, { recursive: true });
  return path.join(screenshotDirectory, name);
}

async function login(page: Page, email: string, expectedPath: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(new RegExp(`${expectedPath}$`));
}

async function ensureCandidate(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(CANDIDATE_EMAIL);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  if (/\/candidate$/.test(page.url())) return;

  await page.goto("/register/candidate");
  await page.getByLabel("Email").fill(CANDIDATE_EMAIL);
  await page.getByLabel(/Display name/).fill("Fictional Browser Candidate");
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByLabel("Confirm password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  if (/\/candidate$/.test(page.url())) return;

  for (let attempt = 0; attempt < 3; attempt += 1) {
    await page.goto("/login");
    await page.getByLabel("Email").fill(CANDIDATE_EMAIL);
    await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
    await page.getByRole("button", { name: "Sign in" }).click();
    if (/\/candidate$/.test(page.url())) return;
    if (attempt < 2) await page.waitForTimeout(750);
  }
  throw new Error("Fictional candidate fixture could not sign in for the role-boundary check.");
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
  await expect(page.getByRole("heading", { name: heading }).first()).toBeVisible({ timeout: 60_000 });
  await assertNoOverflow(page);
  await assertAccessibleControls(page);
  await page.screenshot({ path: screenshot(file), fullPage: true });
}

test("Phase 15E administrator workspace acceptance covers supported routes and boundaries", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await login(page, ADMIN_EMAIL, "/admin");
  await expect(page.getByRole("heading", { name: /System overview/i })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toContainText("Workspace");
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toContainText("Infrastructure");
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toContainText("Governance");
  await expect(page.getByText("Candidates", { exact: true })).toBeVisible();
  await expect(page.getByText("Employers", { exact: true })).toBeVisible();
  await expect(page.getByText("Administrators", { exact: true })).toBeVisible();
  await expect(page.getByText(/without private candidate content/i)).toBeVisible();
  const overviewText = await page.locator("body").innerText();
  expect(overviewText).not.toMatch(/phase13h-fictional-resume|candidate@example\.invalid|password hash|refresh token/i);
  await assertNoOverflow(page);
  await assertAccessibleControls(page);
  await page.screenshot({ path: screenshot("administrator-overview-desktop-light.png"), fullPage: true });

  const routes: Array<[string, RegExp, string]> = [
    ["/admin/users", /User management/i, "administrator-users-desktop-light.png"],
    ["/admin/health", /System health/i, "administrator-health-desktop-light.png"],
    ["/admin/models", /AI model monitoring/i, "administrator-models-desktop-light.png"],
    ["/admin/audit", /Audit logs/i, "administrator-audit-desktop-light.png"],
    ["/admin/reports", /Operational reports/i, "administrator-reports-desktop-light.png"],
    ["/admin/settings", /^Settings$/i, "administrator-settings-desktop-light.png"],
  ];
  for (const [route, heading, file] of routes) await captureRoute(page, route, heading, file);

  await page.goto("/admin/models");
  await expect(page.getByText(/No accuracy or fairness claim/i)).toBeVisible();
  await expect(page.getByText(/Skill-gap qualification remains false/i)).toBeVisible();
  await page.getByRole("button", { name: "Use dark theme" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.screenshot({ path: screenshot("administrator-models-desktop-dark.png"), fullPage: true });

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/admin");
  await expect(page.getByRole("heading", { name: /System overview/i })).toBeVisible();
  await assertNoOverflow(page);
  await page.screenshot({ path: screenshot("administrator-overview-mobile-dark.png"), fullPage: true });
  const navigationTrigger = page.getByRole("button", { name: "Open navigation" });
  await navigationTrigger.click();
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();
  await page.screenshot({ path: screenshot("administrator-navigation-mobile-dark.png"), fullPage: true });
  await page.keyboard.press("Escape");
  await expect(navigationTrigger).toBeFocused();

  for (const width of [360, 390, 768, 1280, 1440]) {
    await page.setViewportSize({ width, height: width < 600 ? 844 : 900 });
    await page.goto("/admin");
    await expect(page.getByRole("heading", { name: /System overview/i })).toBeVisible();
    await assertNoOverflow(page);
  }

  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await expect(page).toHaveURL(/\/login(?:\?.*)?$/);
  await ensureCandidate(page);
  await page.goto("/admin");
  await expect(page).not.toHaveURL(/\/admin(?:\/|$)/);
});
