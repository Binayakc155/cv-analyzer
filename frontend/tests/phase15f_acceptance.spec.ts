import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const PASSWORD = "Phase13HBrowserTest123";
const CANDIDATE_EMAIL = "phase13h-candidate@example.com";
const EMPLOYER_EMAIL = "phase13h-employer@example.com";
const ADMIN_EMAIL = "phase13h-admin@example.com";
const root = path.resolve(__dirname, "../..");
const screenshotDirectory = path.resolve(root, process.env.PHASE15F_SCREENSHOT_DIR ?? "samples/screenshots/phase15f");
const routeResults: Array<{ route: string; role: string; heading: string; status: "passed" }> = [];

function screenshot(name: string) {
  fs.mkdirSync(screenshotDirectory, { recursive: true });
  return path.join(screenshotDirectory, name);
}

async function setTheme(page: Page, theme: "light" | "dark") {
  const current = await page.locator("html").getAttribute("data-theme");
  if (current !== theme) {
    await page.getByRole("button", { name: theme === "dark" ? "Use dark theme" : "Use light theme" }).click();
  }
  await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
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

async function captureRoute(page: Page, route: string, role: string, heading: string, file: string, theme: "light" | "dark" = "light") {
  await page.goto(route);
  await expect(page.getByRole("heading", { name: new RegExp(heading, "i") }).first()).toBeVisible({ timeout: 60_000 });
  await setTheme(page, theme);
  await assertNoOverflow(page);
  await assertAccessibleControls(page);
  await page.screenshot({ path: screenshot(file), fullPage: true });
  routeResults.push({ route, role, heading, status: "passed" });
}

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
  if (role === "candidate") await page.getByLabel(/Display name/).fill("Fictional Acceptance Candidate");
  else await page.getByLabel("Organization name").fill("Fictional Acceptance Labs");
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
  throw new Error(`Fictional ${role} account could not be established for Phase 15F.`);
}

test("Phase 15F final route acceptance and representative screenshot evidence", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });

  await captureRoute(page, "/", "public", "Beyond the resume", "landing-desktop-dark.png", "dark");
  await page.goto("/");
  await setTheme(page, "light");
  await expect(page.getByRole("link", { name: "For candidates" })).toHaveAttribute("href", "/register/candidate");
  await expect(page.getByRole("link", { name: "For employers" })).toHaveAttribute("href", "/register/employer");
  await expect(page.getByText(/no automatic candidate rejection/i)).toBeVisible();
  await assertNoOverflow(page);
  await page.screenshot({ path: screenshot("landing-desktop-light.png"), fullPage: true });

  await captureRoute(page, "/login", "public", "Welcome back", "login-desktop-dark.png", "dark");
  await captureRoute(page, "/register", "public", "Create your workspace", "register-desktop-light.png");
  await captureRoute(page, "/register/candidate", "public", "Create your candidate account", "register-candidate-desktop-light.png");
  await captureRoute(page, "/register/employer", "public", "Create an employer account", "register-employer-desktop-light.png");
  for (const route of ["/", "/login", "/register", "/register/candidate", "/register/employer"]) {
    await page.goto(route);
    await assertNoOverflow(page);
  }

  await ensureAccount(page, "candidate", CANDIDATE_EMAIL);
  await setTheme(page, "light");
  const candidateRoutes: Array<[string, string, string, string]> = [
    ["/candidate", "candidate", "Candidate overview", "candidate-overview-light.png"],
    ["/candidate/resumes", "candidate", "My resumes", "candidate-resumes-light.png"],
    ["/candidate/skills", "candidate", "Skill analysis", "candidate-skills-light.png"],
    ["/candidate/jobs", "candidate", "Browse jobs", "candidate-jobs-light.png"],
    ["/candidate/matching", "candidate", "Job matching", "candidate-matching-light.png"],
    ["/candidate/recommendations", "candidate", "Recommended jobs", "candidate-recommendations-light.png"],
    ["/candidate/applications", "candidate", "Applications", "candidate-applications-light.png"],
    ["/candidate/review", "candidate", "Resume review", "candidate-review-light.png"],
    ["/candidate/gaps", "candidate", "Skill gaps", "candidate-gaps-light.png"],
    ["/candidate/roadmap", "candidate", "Learning roadmap", "candidate-roadmap-light.png"],
    ["/candidate/reports", "candidate", "Reports", "candidate-reports-light.png"],
    ["/candidate/settings", "candidate", "Settings", "candidate-settings-light.png"],
  ];
  for (const [route, role, heading, file] of candidateRoutes) await captureRoute(page, route, role, heading, file);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/candidate");
  await setTheme(page, "dark");
  await assertNoOverflow(page);
  await page.screenshot({ path: screenshot("candidate-overview-mobile-dark.png"), fullPage: true });
  await page.getByRole("button", { name: "Open navigation" }).click();
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();
  await page.screenshot({ path: screenshot("candidate-navigation-mobile-dark.png"), fullPage: true });
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Open navigation" })).toBeFocused();
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await expect(page).toHaveURL(/\/login(?:\?.*)?$/);

  await ensureAccount(page, "employer", EMPLOYER_EMAIL);
  await page.setViewportSize({ width: 1440, height: 900 });
  await setTheme(page, "light");
  const employerRoutes: Array<[string, string, string, string]> = [
    ["/employer", "employer", "Recruitment overview", "employer-overview-light.png"],
    ["/employer/jobs", "employer", "Job management", "employer-jobs-light.png"],
    ["/employer/applications", "employer", "Applications", "employer-applications-light.png"],
    ["/employer/ranking", "employer", "Candidate ranking", "employer-ranking-light.png"],
    ["/employer/review", "employer", "Authorized resume review", "employer-review-light.png"],
    ["/employer/analytics", "employer", "Recruitment analytics", "employer-analytics-light.png"],
    ["/employer/reports", "employer", "Recruitment reports", "employer-reports-light.png"],
    ["/employer/settings", "employer", "Settings", "employer-settings-light.png"],
  ];
  for (const [route, role, heading, file] of employerRoutes) await captureRoute(page, route, role, heading, file);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/employer");
  await setTheme(page, "dark");
  await assertNoOverflow(page);
  await page.screenshot({ path: screenshot("employer-overview-mobile-dark.png"), fullPage: true });
  await page.getByRole("button", { name: "Open navigation" }).click();
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();
  await page.screenshot({ path: screenshot("employer-navigation-mobile-dark.png"), fullPage: true });
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Open navigation" })).toBeFocused();
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await expect(page).toHaveURL(/\/login(?:\?.*)?$/);

  await signIn(page, ADMIN_EMAIL, /\/admin$/);
  await page.setViewportSize({ width: 1440, height: 900 });
  await setTheme(page, "light");
  const adminRoutes: Array<[string, string, string, string]> = [
    ["/admin", "administrator", "System overview", "administrator-overview-light.png"],
    ["/admin/users", "administrator", "User management", "administrator-users-light.png"],
    ["/admin/health", "administrator", "System health", "administrator-health-light.png"],
    ["/admin/models", "administrator", "AI model monitoring", "administrator-models-light.png"],
    ["/admin/audit", "administrator", "Audit logs", "administrator-audit-light.png"],
    ["/admin/reports", "administrator", "Operational reports", "administrator-reports-light.png"],
    ["/admin/settings", "administrator", "Settings", "administrator-settings-light.png"],
  ];
  for (const [route, role, heading, file] of adminRoutes) await captureRoute(page, route, role, heading, file);
  await page.goto("/admin/models");
  await expect(page.getByText(/No accuracy or fairness claim/i)).toBeVisible();
  await expect(page.getByText(/Skill-gap qualification remains false/i)).toBeVisible();
  await setTheme(page, "dark");
  await page.screenshot({ path: screenshot("administrator-models-dark.png"), fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/admin");
  await setTheme(page, "dark");
  await assertNoOverflow(page);
  await page.screenshot({ path: screenshot("administrator-overview-mobile-dark.png"), fullPage: true });
  await page.getByRole("button", { name: "Open navigation" }).click();
  await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();
  await page.screenshot({ path: screenshot("administrator-navigation-mobile-dark.png"), fullPage: true });
  await page.keyboard.press("Escape");
  await expect(page.getByRole("button", { name: "Open navigation" })).toBeFocused();
  await page.getByRole("button", { name: "Sign out", exact: true }).click();
  await expect(page).toHaveURL(/\/login(?:\?.*)?$/);

  await page.goto("/candidate");
  await expect(page).not.toHaveURL(/\/candidate(?:\/|$)/);
  await page.goto("/employer");
  await expect(page).not.toHaveURL(/\/employer(?:\/|$)/);
  await page.goto("/admin");
  await expect(page).not.toHaveURL(/\/admin(?:\/|$)/);

  fs.mkdirSync(path.join(root, "frontend", "test-results"), { recursive: true });
  fs.writeFileSync(path.join(root, "frontend", "test-results", "phase15f-route-results.json"), JSON.stringify({ generated_at: new Date().toISOString(), routes: routeResults }, null, 2), "utf8");
});
