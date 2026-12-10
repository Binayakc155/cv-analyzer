import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const PASSWORD = "Phase13HBrowserTest123";
const CANDIDATE_EMAIL = "phase13h-candidate@example.com";
const projectRoot = path.resolve(__dirname, "../..");
const screenshotDirectory = path.resolve(projectRoot, process.env.PHASE_SCREENSHOT_DIR ?? "samples/screenshots/phase13i_e");

function screenshot(name: string) {
  fs.mkdirSync(screenshotDirectory, { recursive: true });
  return path.join(screenshotDirectory, name);
}

async function assertNoHorizontalOverflow(page: Page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
  expect(overflow, `horizontal overflow at ${await page.evaluate(() => window.innerWidth)}px`).toBe(false);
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

async function login(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(CANDIDATE_EMAIL);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/candidate$/);
}

test("Phase 13I-E candidate portal responsive, theme and evidence surfaces", async ({ page }) => {
  await login(page);
  await expect(page.getByRole("heading", { name: /Candidate overview/i })).toBeVisible();
  await expect(page.getByText(/Evidence-led workspace/i)).toBeVisible();
  await assertAccessibleControls(page);
  await assertNoHorizontalOverflow(page);
  await page.screenshot({ path: screenshot("after-candidate-dashboard-desktop-light.png"), fullPage: true });

  const routes = [
    ["/candidate/resumes", "My resumes", "after-candidate-resumes-desktop-light.png"],
    ["/candidate/skills", "Skill analysis", "after-candidate-skills-desktop-light.png"],
    ["/candidate/matching", "Job matching", "after-candidate-matching-desktop-light.png"],
    ["/candidate/recommendations", "Recommended jobs", "after-candidate-recommendations-desktop-light.png"],
    ["/candidate/gaps", "Skill gaps", "after-candidate-gaps-desktop-light.png"],
    ["/candidate/roadmap", "Learning roadmap", "after-candidate-roadmap-desktop-light.png"],
  ] as const;

  for (const [route, heading, file] of routes) {
    await page.goto(route);
    await expect(page.getByRole("heading", { name: heading, exact: true })).toBeVisible();
    await assertAccessibleControls(page);
    await assertNoHorizontalOverflow(page);
    await page.screenshot({ path: screenshot(file), fullPage: true });
  }

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/candidate/resumes");
  await expect(page.getByRole("button", { name: "Open navigation" })).toBeVisible();
  await page.getByRole("button", { name: "Open navigation" }).click();
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toContainText("Resume intelligence");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Open navigation" })).toBeFocused();
  await page.getByRole("button", { name: "Use dark theme" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.screenshot({ path: screenshot("after-candidate-resumes-mobile-dark.png"), fullPage: true });
  await page.goto("/candidate/roadmap");
  await assertNoHorizontalOverflow(page);
  await page.screenshot({ path: screenshot("after-candidate-roadmap-mobile-dark.png"), fullPage: true });

  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.reload();
  const transitionDuration = await page.locator("a").first().evaluate((element) => getComputedStyle(element).transitionDuration);
  expect(["0s", "0.01ms", "1e-05s"]).toContain(transitionDuration);
  for (const width of [360, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: width < 600 ? 844 : 900 });
    await assertNoHorizontalOverflow(page);
  }
});
