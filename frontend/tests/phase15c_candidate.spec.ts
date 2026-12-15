import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const PASSWORD = "Phase13HBrowserTest123";
const CANDIDATE_EMAIL = "phase13h-candidate@example.com";
const projectRoot = path.resolve(__dirname, "../..");
const screenshotDirectory = path.resolve(projectRoot, process.env.PHASE15C_SCREENSHOT_DIR ?? "samples/screenshots/phase15c/after");

function screenshot(name: string) {
  fs.mkdirSync(screenshotDirectory, { recursive: true });
  return path.join(screenshotDirectory, name);
}

async function login(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(CANDIDATE_EMAIL);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  try {
    await expect(page).toHaveURL(/\/candidate$/, { timeout: 8_000 });
  } catch {
    await page.goto("/register/candidate");
    await page.getByLabel("Email").fill(CANDIDATE_EMAIL);
    await page.getByLabel(/Display name/).fill("Fictional Phase 15C Candidate");
    await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
    await page.getByLabel("Confirm password").fill(PASSWORD);
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page).toHaveURL(/\/candidate$/);
  }
}

async function assertNoHorizontalOverflow(page: Page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
  expect(overflow, `horizontal overflow at ${await page.evaluate(() => window.innerWidth)}px`).toBe(false);
}

test("Phase 15C candidate baseline captures supported workspace routes", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await login(page);

  const routes = [
    ["/candidate", "Candidate overview", "candidate-overview-desktop-light.png"],
    ["/candidate/resumes", "My resumes", "candidate-resumes-desktop-light.png"],
    ["/candidate/skills", "Skill analysis", "candidate-skills-desktop-light.png"],
    ["/candidate/jobs", "Browse jobs", "candidate-jobs-desktop-light.png"],
    ["/candidate/matching", "Job matching", "candidate-matching-desktop-light.png"],
    ["/candidate/recommendations", "Recommended jobs", "candidate-recommendations-desktop-light.png"],
    ["/candidate/applications", "Applications", "candidate-applications-desktop-light.png"],
    ["/candidate/review", "Resume review", "candidate-review-desktop-light.png"],
    ["/candidate/gaps", "Skill gaps", "candidate-gaps-desktop-light.png"],
    ["/candidate/roadmap", "Learning roadmap", "candidate-roadmap-desktop-light.png"],
    ["/candidate/reports", "Reports", "candidate-reports-desktop-light.png"],
    ["/candidate/settings", "Settings", "candidate-settings-desktop-light.png"],
  ] as const;

  for (const [route, heading, file] of routes) {
    if (route !== "/candidate") await page.goto(route);
    await expect(page.getByRole("heading", { name: heading, exact: true })).toBeVisible();
    await assertNoHorizontalOverflow(page);
    await page.screenshot({ path: screenshot(file), fullPage: true });
  }

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/candidate");
  await expect(page.getByRole("heading", { name: "Candidate overview", exact: true })).toBeVisible();
  await assertNoHorizontalOverflow(page);
  await page.screenshot({ path: screenshot("candidate-overview-mobile-light.png"), fullPage: true });
  await page.getByRole("button", { name: "Open navigation" }).click();
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();
  await page.screenshot({ path: screenshot("candidate-navigation-mobile-light.png"), fullPage: true });
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Open navigation" })).toBeFocused();
  await page.getByRole("button", { name: "Use dark theme" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.reload();
  await expect(page.getByRole("heading", { name: "Candidate overview", exact: true })).toBeVisible();
  await page.screenshot({ path: screenshot("candidate-overview-mobile-dark.png"), fullPage: true });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.reload();
  const transitionDuration = await page.locator("a").first().evaluate((element) => getComputedStyle(element).transitionDuration);
  expect(["0s", "0.01ms", "1e-05s"]).toContain(transitionDuration);
  for (const width of [360, 768, 1280, 1440]) {
    await page.setViewportSize({ width, height: width < 600 ? 844 : 900 });
    await assertNoHorizontalOverflow(page);
  }
});
