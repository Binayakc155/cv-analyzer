import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const PASSWORD = "Phase13HBrowserTest123";
const EMPLOYER_EMAIL = "phase13h-employer-f@example.com";
const ADMIN_EMAIL = "phase13h-admin@example.com";
const root = path.resolve(__dirname, "../..");
const screenshotDirectory = process.env.PHASE_SCREENSHOT_DIR ? path.resolve(root, process.env.PHASE_SCREENSHOT_DIR) : path.join(root, "samples", "screenshots", "phase13i_f");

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

async function ensureEmployer(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(EMPLOYER_EMAIL);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await page.waitForURL(/\/employer$|\/login(?:\?.*)?$/, { timeout: 10_000 }).catch(() => undefined);
  if (/\/employer$/.test(page.url())) return;
  await page.goto("/register/employer");
  const registrationHeading = page.getByRole("heading", { name: /Create an employer account/i });
  if (await registrationHeading.isVisible().catch(() => false)) {
    await page.getByLabel("Email").fill(EMPLOYER_EMAIL);
    await page.getByLabel("Organization name").fill("Fictional Browser Labs");
    await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
    await page.getByLabel("Confirm password").fill(PASSWORD);
    await page.getByRole("button", { name: "Create account" }).click();
    if (await page.getByText(/account with this email already exists/i).isVisible().catch(() => false)) {
      await page.getByRole("link", { name: /Sign in/i }).click();
      await page.getByLabel("Email").fill(EMPLOYER_EMAIL);
      await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
      await page.getByRole("button", { name: "Sign in" }).click();
    }
  }
  await expect(page).toHaveURL(/\/employer$/);
}

async function assertNoOverflow(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
}

test.describe.serial("Phase 13I-F employer and administrator refinement", () => {
  test("employer workspace navigation, privacy boundary and responsive states", async ({ page }) => {
    await ensureEmployer(page);
    await expect(page.getByRole("heading", { name: /Recruitment overview/i })).toBeVisible();
    await expect(page.getByRole("navigation", { name: "Primary navigation" })).toContainText("Recruitment");
    await expect(page.getByRole("navigation", { name: "Breadcrumb" })).toContainText("overview");
    await expect(page.getByText(/authorized candidate evidence/i)).toBeVisible();
    await page.setViewportSize({ width: 360, height: 844 });
    await page.getByRole("button", { name: "Open navigation" }).click();
    await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("button", { name: "Open navigation" })).toBeFocused();
    await assertNoOverflow(page);
    await page.goto("/employer/ranking");
    await expect(page.getByRole("heading", { name: /Candidate ranking/i })).toBeVisible();
    await expect(page.getByText(/not hiring probabilities/i)).toBeVisible();
    await page.screenshot({ path: screenshot("employer-ranking-mobile-light.png"), fullPage: true });
    await page.getByRole("button", { name: "Use dark theme" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/employer/jobs");
    await expect(page.getByLabel("Job title", { exact: true })).toBeVisible();
    await page.screenshot({ path: screenshot("employer-jobs-desktop-dark.png"), fullPage: true });
    for (const width of [360, 390, 768, 1024, 1440]) {
      await page.setViewportSize({ width, height: width < 600 ? 844 : 900 });
      await page.goto("/employer");
      await expect(page.getByRole("heading", { name: /Recruitment overview/i })).toBeVisible();
      await assertNoOverflow(page);
    }
    await page.getByRole("button", { name: "Sign out", exact: true }).click();
  });

  test("administrator operational views, labels and private-content boundary", async ({ page }) => {
    await login(page, ADMIN_EMAIL, "/admin");
    await expect(page.getByRole("navigation", { name: "Primary navigation" })).toContainText("Infrastructure");
    await expect(page.getByRole("navigation", { name: "Breadcrumb" })).toContainText("overview");
    await expect(page.getByText(/without private candidate content/i)).toBeVisible();
    await page.goto("/admin/users");
    await expect(page.getByLabel("Search by email")).toBeVisible();
    await expect(page.getByLabel("Role")).toBeVisible();
    await expect(page.getByText(/last-administrator lockout/i)).toBeVisible();
    await page.setViewportSize({ width: 390, height: 844 });
    await assertNoOverflow(page);
    await page.screenshot({ path: screenshot("administrator-users-mobile-light.png"), fullPage: true });
    await page.goto("/admin/models");
    await expect(page.getByText(/No accuracy or fairness claim/i)).toBeVisible();
    await expect(page.getByText(/Skill-gap qualification remains false/i)).toBeVisible();
    await page.screenshot({ path: screenshot("administrator-models-mobile-light.png"), fullPage: true });
    for (const width of [360, 390, 768, 1024, 1440]) {
      await page.setViewportSize({ width, height: width < 600 ? 844 : 900 });
      await page.goto("/admin");
      await expect(page.getByRole("heading", { name: /System overview/i })).toBeVisible();
      await assertNoOverflow(page);
    }
    await page.getByRole("button", { name: "Sign out", exact: true }).click();
  });
});
