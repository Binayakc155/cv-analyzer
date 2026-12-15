import { expect, test, type Locator, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const PASSWORD = "Phase13HBrowserTest123";
const CANDIDATE_EMAIL = "phase13h-candidate@example.com";
const EMPLOYER_EMAIL = "phase13h-employer@example.com";
const ADMIN_EMAIL = "phase13h-admin@example.com";
const root = path.resolve(__dirname, "../..");
const screenshotDirectory = process.env.PHASE_SCREENSHOT_DIR ? path.resolve(root, process.env.PHASE_SCREENSHOT_DIR) : path.join(root, "samples", "screenshots", "phase13h");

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

async function register(page: Page, role: "candidate" | "employer", email: string) {
  await page.goto(`/register/${role}`);
  await expect(page.getByRole("heading", { name: role === "candidate" ? /Create your candidate account/i : /Create an employer account/i })).toBeVisible();
  await page.getByLabel("Email").fill(email);
  if (role === "candidate") await page.getByLabel(/Display name/).fill("Fictional Browser Candidate");
  else await page.getByLabel("Organization name").fill("Fictional Browser Labs");
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByLabel("Confirm password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  try {
    await expect(page).toHaveURL(new RegExp(`/${role}$`), { timeout: 8_000 });
    if (new URL(page.url()).pathname === `/${role}`) return;
  } catch { /* registration may require the documented sign-in fallback */ }
  for (let attempt = 0; attempt < 3; attempt += 1) {
    await page.goto("/login");
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
    await page.getByRole("button", { name: "Sign in" }).click();
    try {
      await expect(page).toHaveURL(new RegExp(`/${role}$`), { timeout: 5_000 });
      return;
    } catch {
      if (attempt === 2) throw new Error(`Fictional ${role} fixture could not sign in after registration fallback.`);
      await page.waitForTimeout(1_000);
    }
  }
}

async function login(page: Page, email: string, expectedPath: string) {
  await page.goto("/login?next=https%3A%2F%2Fevil.example");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(new RegExp(`${expectedPath}$`));
  expect(page.url()).not.toContain("evil.example");
}

async function chooseOption(select: Locator, text: string) {
  const option = select.locator("option").filter({ hasText: text }).first();
  const value = await option.getAttribute("value");
  expect(value).toBeTruthy();
  await select.selectOption(value!);
}

function apiResponse(page: Page, pathFragment: string, method: string, status?: number | ((value: number) => boolean)) {
  return page.waitForResponse((response) => {
    const matchesStatus = status === undefined
      ? response.ok()
      : typeof status === "number" ? response.status() === status : status(response.status());
    return response.url().includes(pathFragment) && response.request().method() === method && matchesStatus;
  }, { timeout: 240_000 });
}

test.describe.serial("Phase 13H browser acceptance", () => {
  test("public website, themes, navigation and responsive layout", async ({ page }) => {
    await page.goto("/");
    await expect(page).toHaveTitle(/CV Analyzer/);
    await expect(page.getByRole("heading", { name: /AI-powered resume analysis/i })).toBeVisible();
    await expect(page.getByRole("link", { name: "For candidates" })).toHaveAttribute("href", "/register/candidate");
    await expect(page.getByRole("link", { name: "For employers" })).toHaveAttribute("href", "/register/employer");
    await expect(page.getByText(/no automatic candidate rejection/i)).toBeVisible();
    await page.screenshot({ path: screenshot("landing-desktop.png"), fullPage: true });
    for (const width of [360, 390, 768, 1024, 1440]) {
      await page.setViewportSize({ width, height: width < 600 ? 844 : 900 });
      await page.reload();
      await assertNoHorizontalOverflow(page);
      await assertAccessibleControls(page);
    }
    await page.setViewportSize({ width: 390, height: 844 });
    await page.reload();
    await page.getByRole("button", { name: "Use dark theme" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await page.screenshot({ path: screenshot("landing-mobile-dark.png"), fullPage: true });
    await page.goto("/login");
    await expect(page).toHaveURL(/\/login(?:\?.*)?$/);
    await page.getByRole("link", { name: /Create an account/i }).click();
    await expect(page).toHaveURL(/\/register$/);
  });

  test("candidate registration, authenticated shell, mobile navigation and session cookies", async ({ page, context }) => {
    await register(page, "candidate", CANDIDATE_EMAIL);
    await expect(page.getByRole("heading", { name: /Candidate overview/i })).toBeVisible();
    await expect(page.getByText(CANDIDATE_EMAIL)).toBeVisible();
    const cookies = await context.cookies();
    expect(cookies.find((cookie) => cookie.name === "cv_access_token")?.httpOnly).toBe(true);
    expect(cookies.find((cookie) => cookie.name === "cv_refresh_token")?.httpOnly).toBe(true);
    expect(cookies.find((cookie) => cookie.name === "cv_csrf_token")?.httpOnly).toBe(false);
    await page.setViewportSize({ width: 390, height: 844 });
    const navigationTrigger = page.getByRole("button", { name: "Open navigation" });
    await navigationTrigger.click();
    await expect(navigationTrigger).toHaveAttribute("aria-expanded", "true");
    await expect(page.getByRole("navigation", { name: "Primary navigation" })).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(navigationTrigger).toHaveAttribute("aria-expanded", "false");
    await expect(navigationTrigger).toBeFocused();
    await navigationTrigger.click();
    await page.getByRole("link", { name: "My resumes" }).click();
    await expect(page).toHaveURL(/\/candidate\/resumes$/);
    await assertNoHorizontalOverflow(page);
    await page.screenshot({ path: screenshot("candidate-resumes-mobile.png"), fullPage: true });
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page).toHaveURL(/\/login(?:\?.*)?$/);
  });

  test("employer registration, job lifecycle and protected role boundaries", async ({ page }) => {
    await register(page, "employer", EMPLOYER_EMAIL);
    await expect(page.getByRole("heading", { name: /Recruitment overview/i })).toBeVisible();
    await page.goto("/candidate");
    await expect(page).not.toHaveURL(/\/candidate(?:\/|$)/);
    if (/\/login(?:\?|$)/.test(page.url())) {
      await login(page, EMPLOYER_EMAIL, "/employer");
    } else {
      await expect(page).toHaveURL(/\/employer$/);
    }
    await page.goto("/employer/jobs");
    await expect(page.getByRole("heading", { name: /Job management/i })).toBeVisible();
    await expect(page.getByText("Create job", { exact: true }).first()).toBeVisible();
    for (const label of ["Job title", "Location", "Employment type", "Status", "Job description"]) await expect(page.getByLabel(label, { exact: true })).toBeVisible();
    await page.getByPlaceholder("Job title").fill("Fictional Browser Analyst");
    await page.getByPlaceholder("Location").fill("Kathmandu");
    await page.getByPlaceholder("Employment type").fill("Full-time");
    await page.getByPlaceholder("Job description").fill("Python FastAPI PostgreSQL SQL testing and evidence review experience preferred.");
    await page.getByRole("combobox").last().selectOption("published");
    await page.getByRole("button", { name: "Create job" }).click();
    await expect(page.getByText("Fictional Browser Analyst", { exact: true })).toBeVisible({ timeout: 30_000 });
    await expect(page.getByRole("button", { name: /Delete Fictional Browser Analyst/i })).toBeVisible();
    await page.getByRole("button", { name: "Fictional Browser Analyst", exact: true }).click();
    await page.getByRole("button", { name: "Extract requirements" }).click();
    await expect(page.getByText(/Requirements for Fictional Browser Analyst/i)).toBeVisible({ timeout: 120_000 });
    for (const route of ["/employer/applications", "/employer/ranking", "/employer/review", "/employer/analytics", "/employer/reports", "/employer/settings"]) {
      await page.goto(route);
      await expect(page).not.toHaveURL(/\/login(?:\?|$)/);
    }
    await page.goto("/employer/jobs");
    await page.screenshot({ path: screenshot("employer-jobs.png"), fullPage: true });
    await page.getByRole("button", { name: "Sign out", exact: true }).click();
    await expect(page).toHaveURL(/\/login(?:\?.*)?$/);
  });

  test("administrator login, operational views and private-data boundary", async ({ page }) => {
    await login(page, ADMIN_EMAIL, "/admin");
    await expect(page.getByRole("heading", { name: /System overview/i })).toBeVisible();
    await page.goto("/admin/models");
    await expect(page.getByRole("heading", { name: /AI model monitoring/i })).toBeVisible();
    await expect(page.getByText(/No accuracy or fairness claim/i)).toBeVisible();
    await expect(page.getByText(/skill-gap qualification remains false/i)).toBeVisible();
    await page.screenshot({ path: screenshot("administrator-models.png"), fullPage: true });
    await page.goto("/admin/users");
    await expect(page.getByRole("heading", { name: /User management/i })).toBeVisible();
    for (const route of ["/admin/health", "/admin/audit", "/admin/reports", "/admin/settings"]) {
      await page.goto(route);
      await expect(page).not.toHaveURL(/\/login(?:\?|$)/);
    }
    await page.goto("/candidate");
    await expect(page).not.toHaveURL(/\/candidate(?:\/|$)/);
    await expect(page).toHaveURL(/\/(?:admin|login)(?:\?.*)?$/);
    if (/\/admin(?:\/|$)/.test(page.url())) {
      await page.getByRole("button", { name: /Sign out/i }).click();
      await expect(page).toHaveURL(/\/login(?:\?.*)?$/);
    } else {
      // The protected-route boundary may redirect directly to login after
      // rejecting the cross-role navigation; there is then no sign-out control.
      await expect(page).toHaveURL(/\/login(?:\?.*)?$/);
    }
  });

  test("candidate core feature surfaces, upload, extraction and report controls", async ({ page }) => {
    await login(page, CANDIDATE_EMAIL, "/candidate");
    const timings: Record<string, number> = {};
    const mark = (name: string, started: number) => { timings[`${name}_ms`] = Date.now() - started; };
    const resume = path.join(root, "samples", "phase13h-fictional-resume.txt");
    await page.goto("/candidate/resumes");
    let started = Date.now();
    const uploadResponse = apiResponse(page, "/api/backend/api/v1/resumes/upload", "POST", 201);
    await page.locator('input[type="file"]').setInputFiles(resume);
    await uploadResponse;
    await expect(page.getByRole("status")).toContainText(/Resume uploaded/i, { timeout: 30_000 });
    await expect(page.getByText("phase13h-fictional-resume.txt")).toBeVisible();
    const duplicateResponse = apiResponse(page, "/api/backend/api/v1/resumes/upload", "POST", 409);
    await page.locator('input[type="file"]').setInputFiles(resume);
    await duplicateResponse;
    await expect(page.getByRole("status")).toContainText(/already been uploaded/i, { timeout: 30_000 });
    mark("resume_upload_and_duplicate", started);
    started = Date.now();
    const extractionResponsePromise = apiResponse(page, "/api/backend/api/v1/resumes/", "POST");
    await page.getByRole("button", { name: "Extract" }).click();
    const extractionResponse = await extractionResponsePromise;
    await expect(page.getByRole("status")).toContainText(/Extraction completed/i, { timeout: 120_000 });
    await expect(page.getByText(/Review required/i).first()).toBeVisible();
    expect(await extractionResponse.text()).not.toMatch(/(^|[\\/])models([\\/])/i);
    await expect(page.getByText(/local artifact paths are withheld/i).first()).toBeVisible();
    await expect(page.getByRole("button", { name: /Delete phase13h-fictional-resume\.txt/i })).toBeVisible();
    mark("resume_extraction", started);
    await page.screenshot({ path: screenshot("candidate-extraction.png"), fullPage: true });
    await page.goto("/candidate/skills");
    const resumeOption = page.locator("select option").filter({ hasText: "phase13h-fictional-resume.txt" }).first();
    const resumeValue = await resumeOption.getAttribute("value");
    expect(resumeValue).toBeTruthy();
    await page.getByRole("combobox").first().selectOption(resumeValue!);
    started = Date.now();
    const skillsResponse = apiResponse(page, "/api/backend/api/v1/resumes/", "POST");
    await page.getByRole("button", { name: /Extract skills/i }).click();
    await skillsResponse;
    await expect(page.getByText(/Skill interpretation/i)).toBeVisible({ timeout: 120_000 });
    mark("skill_extraction", started);
    await page.goto("/candidate/jobs");
    await expect(page.getByRole("heading", { name: /Browse jobs/i })).toBeVisible();
    await page.goto("/candidate/matching");
    await expect(page.getByRole("heading", { name: /Job matching/i })).toBeVisible();
    const matchSelects = page.getByRole("combobox");
    await chooseOption(matchSelects.nth(0), "phase13h-fictional-resume.txt");
    await chooseOption(matchSelects.nth(1), "Fictional Browser Analyst");
    started = Date.now();
    const matchResponse = apiResponse(page, "/api/backend/api/v1/matching/analyze", "POST");
    await page.getByRole("button", { name: "Analyze match" }).click();
    await matchResponse;
    await expect(page.getByRole("button", { name: "Generate weighted score" })).toBeVisible({ timeout: 180_000 });
    mark("match_analysis", started);
    started = Date.now();
    const scoreResponse = apiResponse(page, "/api/backend/api/v1/matching/", "POST");
    await page.getByRole("button", { name: "Generate weighted score" }).click();
    await scoreResponse;
    await expect(page.getByText(/Weighted score:/i)).toBeVisible({ timeout: 120_000 });
    mark("match_scoring", started);
    await page.screenshot({ path: screenshot("candidate-matching.png"), fullPage: true });
    await page.goto("/candidate/recommendations");
    await expect(page.getByRole("heading", { name: /Recommended jobs/i })).toBeVisible();
    await chooseOption(page.getByRole("combobox").first(), "phase13h-fictional-resume.txt");
    started = Date.now();
    const recommendationResponse = apiResponse(page, "/api/backend/api/v1/resumes/", "POST");
    await page.getByRole("button", { name: "Generate", exact: true }).click();
    await recommendationResponse;
    await expect(page.getByText(/Experimental relevance output/i).first()).toBeVisible({ timeout: 180_000 });
    mark("recommendations", started);
    await page.goto("/candidate/gaps");
    await expect(page.getByRole("heading", { name: /Skill gaps/i })).toBeVisible();
    const gapSelects = page.getByRole("combobox");
    await chooseOption(gapSelects.nth(0), "phase13h-fictional-resume.txt");
    await chooseOption(gapSelects.nth(1), "Fictional Browser Analyst");
    started = Date.now();
    const gapResponse = apiResponse(page, "/api/backend/api/v1/skill-gaps/analyze", "POST");
    await page.getByRole("button", { name: "Analyze gaps" }).click();
    await gapResponse;
    await expect(page.getByText(/Qualified is false/i)).toBeVisible({ timeout: 180_000 });
    mark("skill_gap_analysis", started);
    const learningNeedButton = page.getByRole("button", { name: "Confirm learning need" }).first();
    if (await learningNeedButton.count()) {
      const confirmationResponse = apiResponse(page, "/api/backend/api/v1/skill-gaps/", "PATCH");
      await learningNeedButton.click();
      await confirmationResponse;
      const roadmapResponse = apiResponse(page, "/api/backend/api/v1/skill-gaps/", "POST");
      await page.getByRole("button", { name: "Create roadmap from confirmations" }).first().click();
      await roadmapResponse;
    }
    await page.goto("/candidate/roadmap");
    await expect(page.getByRole("heading", { name: "Learning roadmap", exact: true })).toBeVisible();
    await expect(page.getByText(/Candidate-reported progress|No learning roadmaps/i).first()).toBeVisible();
    await page.screenshot({ path: screenshot("candidate-roadmap.png"), fullPage: true });
    await page.goto("/candidate/applications");
    const applicationSelects = page.getByRole("combobox");
    await chooseOption(applicationSelects.nth(0), "phase13h-fictional-resume.txt");
    await chooseOption(applicationSelects.nth(1), "Fictional Browser Analyst");
    await page.getByRole("button", { name: "Apply with consent" }).click();
    started = Date.now();
    const applicationResponse = apiResponse(page, "/api/backend/api/v1/applications", "POST");
    await page.getByRole("button", { name: "Confirm application" }).click();
    await applicationResponse;
    await expect(page.getByText("submitted", { exact: true }).first()).toBeVisible({ timeout: 60_000 });
    mark("application_submission", started);
    started = Date.now();
    page.once("dialog", (dialog) => void dialog.accept());
    const withdrawalResponse = apiResponse(page, "/api/backend/api/v1/applications/", "POST");
    await page.getByRole("button", { name: "Withdraw" }).click();
    await withdrawalResponse;
    await expect(page.getByText("withdrawn", { exact: true }).first()).toBeVisible({ timeout: 60_000 });
    mark("application_withdrawal", started);
    await page.goto("/candidate/review");
    await chooseOption(page.getByRole("combobox").first(), "phase13h-fictional-resume.txt");
    started = Date.now();
    const anomalyResponse = apiResponse(page, "/api/backend/api/v1/resumes/", "POST");
    await page.getByRole("button", { name: "Run review" }).click();
    await anomalyResponse;
    await expect(page.getByText(/not proof of fraud or dishonesty|No inconsistency analyses/i).first()).toBeVisible({ timeout: 120_000 });
    mark("inconsistency_review", started);
    await page.goto("/candidate/reports");
    await expect(page.getByRole("heading", { name: "Reports", exact: true })).toBeVisible();
    await page.getByLabel("Report format").selectOption("json");
    started = Date.now();
    const reportResponse = apiResponse(page, "/api/backend/api/v1/reports/generate", "POST");
    await page.getByRole("button", { name: "Generate report" }).click();
    await reportResponse;
    await expect(page.getByRole("heading", { name: "Report history", exact: true })).toBeVisible({ timeout: 60_000 });
    mark("report_generation", started);
    const downloadPromise = page.waitForEvent("download");
    await page.getByRole("button", { name: /Download/i }).first().click();
    expect((await downloadPromise).suggestedFilename()).toMatch(/cv-analyzer-.*\.json$/);
    await page.screenshot({ path: screenshot("candidate-reports.png"), fullPage: true });
    fs.writeFileSync(path.join(root, "frontend", "test-results", "phase13h-browser-timings.json"), JSON.stringify(timings, null, 2), "utf8");
    await page.goto("/candidate/settings");
    await expect(page).not.toHaveURL(/\/login(?:\?|$)/);
    await page.getByRole("button", { name: "Sign out", exact: true }).click();
    await expect(page).toHaveURL(/\/login(?:\?.*)?$/);
  });

  test("authorized employer ranking and shared-resume review workflow", async ({ page }) => {
    await login(page, CANDIDATE_EMAIL, "/candidate");
    await page.goto("/candidate/applications");
    await chooseOption(page.getByRole("combobox").nth(0), "phase13h-fictional-resume.txt");
    await chooseOption(page.getByRole("combobox").nth(1), "Fictional Browser Analyst");
    await page.getByRole("button", { name: "Apply with consent" }).click();
    const applicationResponse = apiResponse(page, "/api/backend/api/v1/applications", "POST");
    await page.getByRole("button", { name: "Confirm application" }).click();
    await applicationResponse;
    await expect(page.getByText("submitted", { exact: true }).first()).toBeVisible({ timeout: 60_000 });
    await page.getByRole("button", { name: "Sign out", exact: true }).click();
    await expect(page).toHaveURL(/\/login(?:\?.*)?$/);

    await login(page, EMPLOYER_EMAIL, "/employer");
    await page.goto("/employer/ranking");
    await chooseOption(page.getByRole("combobox").first(), "Fictional Browser Analyst");
    const rankingResponse = apiResponse(page, "/api/backend/api/v1/jobs/", "POST");
    await page.getByRole("button", { name: "Run local ranking" }).click();
    await rankingResponse;
    await expect(page.getByText(/Run history|Ranking result|No ranking results/i).first()).toBeVisible({ timeout: 180_000 });
    await expect(page.getByRole("cell", { name: "0", exact: true })).toHaveCount(0);
    await page.screenshot({ path: screenshot("employer-ranking.png"), fullPage: true });

    await page.goto("/employer/review");
    await expect(page.getByRole("heading", { name: /Authorized resume review/i })).toBeVisible();
    const reviewSelect = page.getByRole("combobox").first();
    await reviewSelect.selectOption({ index: 1 });
    await expect(page.getByText("Shared document", { exact: true })).toBeVisible({ timeout: 60_000 });
    await expect(page.getByText("Extraction evidence", { exact: true })).toBeVisible();
    await page.getByRole("button", { name: "Sign out", exact: true }).click();
    await expect(page).toHaveURL(/\/login(?:\?.*)?$/);
  });
});
