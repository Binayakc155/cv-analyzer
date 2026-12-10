import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const PASSWORD = "Phase13HBrowserTest123";
const CANDIDATE_EMAIL = "phase13h-candidate@example.com";
const EMPLOYER_EMAIL = "phase13h-employer@example.com";
const ADMIN_EMAIL = "phase13h-admin@example.com";
const projectRoot = path.resolve(__dirname, "../..");
const screenshotDirectory = path.resolve(projectRoot, process.env.PHASE_SCREENSHOT_DIR ?? "samples/screenshots/phase13i_h");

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

async function login(page: Page, email: string, expectedPath: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(new RegExp(`${expectedPath}$`));
}

async function recordPerformance(page: Page, label: string) {
  const timing = await page.evaluate((name) => {
    const navigation = performance.getEntriesByType("navigation")[0] as PerformanceNavigationTiming | undefined;
    if (!navigation) return { label: name, available: false };
    return {
      label: name,
      available: true,
      domContentLoadedMs: Math.round(navigation.domContentLoadedEventEnd),
      loadEventMs: Math.round(navigation.loadEventEnd),
      responseMs: Math.round(navigation.responseEnd - navigation.requestStart),
      transferSizeBytes: navigation.transferSize,
    };
  }, label);
  console.log(`[phase13i-h] performance ${JSON.stringify(timing)}`);
}

async function verifyRoute(page: Page, route: string, heading: RegExp, image: string) {
  await page.goto(route);
  await expect(page.getByRole("heading", { name: heading }).first()).toBeVisible();
  await assertNoHorizontalOverflow(page);
  await assertAccessibleControls(page);
  await page.screenshot({ path: screenshot(image), fullPage: true });
}

test.describe.serial("Phase 13I-H final UI/UX acceptance", () => {
  test("public and candidate final visual states", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: /AI-powered resume analysis/i })).toBeVisible();
    await assertNoHorizontalOverflow(page);
    await assertAccessibleControls(page);
    await recordPerformance(page, "landing-light");
    await page.screenshot({ path: screenshot("landing-light.png"), fullPage: true });
    await page.getByRole("button", { name: "Use dark theme" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await page.screenshot({ path: screenshot("landing-dark.png"), fullPage: true });

    await page.goto("/login");
    await expect(page.getByRole("heading", { name: /Welcome back/i })).toBeVisible();
    await assertAccessibleControls(page);
    await page.screenshot({ path: screenshot("login.png"), fullPage: true });
    await page.goto("/register/candidate");
    await expect(page.getByRole("heading", { name: /Create your candidate account/i })).toBeVisible();
    await assertAccessibleControls(page);
    await page.screenshot({ path: screenshot("register-candidate.png"), fullPage: true });

    await login(page, CANDIDATE_EMAIL, "/candidate");
    await recordPerformance(page, "candidate-overview");
    await expect(page.getByText(/Evidence-led workspace/i)).toBeVisible();
    await page.screenshot({ path: screenshot("candidate-overview.png"), fullPage: true });
    const candidateRoutes: Array<[string, RegExp, string]> = [
      ["/candidate/resumes", /My resumes/i, "candidate-resumes.png"],
      ["/candidate/skills", /Skill analysis/i, "candidate-skills.png"],
      ["/candidate/matching", /Job matching/i, "candidate-matching.png"],
      ["/candidate/recommendations", /Recommended jobs/i, "candidate-recommendations.png"],
      ["/candidate/applications", /Applications/i, "candidate-applications.png"],
      ["/candidate/review", /Resume review/i, "candidate-review.png"],
      ["/candidate/gaps", /Skill gaps/i, "candidate-gaps.png"],
      ["/candidate/roadmap", /Learning roadmap/i, "candidate-roadmap.png"],
      ["/candidate/reports", /Reports/i, "candidate-reports.png"],
    ];
    for (const [route, heading, image] of candidateRoutes) await verifyRoute(page, route, heading, image);

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/candidate/resumes");
    await assertNoHorizontalOverflow(page);
    await page.getByRole("button", { name: "Open navigation" }).click();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("button", { name: "Open navigation" })).toBeFocused();
    await page.screenshot({ path: screenshot("candidate-resumes-mobile.png"), fullPage: true });
    for (const width of [360, 768, 1024, 1440]) {
      await page.setViewportSize({ width, height: width < 600 ? 844 : 900 });
      await assertNoHorizontalOverflow(page);
    }
  });

  test("employer and administrator final states preserve boundaries", async ({ page }) => {
    await login(page, EMPLOYER_EMAIL, "/employer");
    await recordPerformance(page, "employer-overview");
    await expect(page.getByText(/persisted recruitment signals/i)).toBeVisible();
    await page.screenshot({ path: screenshot("employer-overview.png"), fullPage: true });
    const employerRoutes: Array<[string, RegExp, string]> = [
      ["/employer/jobs", /Job management/i, "employer-jobs.png"],
      ["/employer/applications", /Applications/i, "employer-applications.png"],
      ["/employer/ranking", /Candidate ranking/i, "employer-ranking.png"],
      ["/employer/review", /Authorized resume review/i, "employer-review.png"],
      ["/employer/analytics", /Recruitment analytics/i, "employer-analytics.png"],
      ["/employer/reports", /Recruitment reports/i, "employer-reports.png"],
    ];
    for (const [route, heading, image] of employerRoutes) await verifyRoute(page, route, heading, image);
    await page.goto("/employer/ranking");
    await expect(page.getByText(/not hiring probabilities/i).first()).toBeVisible();

    await login(page, ADMIN_EMAIL, "/admin");
    await recordPerformance(page, "administrator-overview");
    await expect(page.getByText(/Operational scope only/i).first()).toBeVisible();
    await page.screenshot({ path: screenshot("administrator-overview.png"), fullPage: true });
    const adminRoutes: Array<[string, RegExp, string]> = [
      ["/admin/users", /User management/i, "administrator-users.png"],
      ["/admin/health", /System health/i, "administrator-health.png"],
      ["/admin/models", /AI model monitoring/i, "administrator-models.png"],
      ["/admin/audit", /Audit logs/i, "administrator-audit.png"],
      ["/admin/reports", /Operational reports/i, "administrator-reports.png"],
    ];
    for (const [route, heading, image] of adminRoutes) await verifyRoute(page, route, heading, image);
    await page.goto("/admin/models");
    await expect(page.getByText(/No accuracy or fairness claim/i)).toBeVisible();
    await expect(page.getByText(/skill-gap qualification remains false/i)).toBeVisible();
    const adminBody = await page.locator("body").innerText();
    expect(adminBody).not.toMatch(/local artifact paths are withheld|candidate@example\.invalid/i);

    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/admin/models");
    await assertNoHorizontalOverflow(page);
    await page.getByRole("button", { name: "Open navigation" }).click();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("button", { name: "Open navigation" })).toBeFocused();
    await page.screenshot({ path: screenshot("administrator-models-mobile.png"), fullPage: true });
  });
});
