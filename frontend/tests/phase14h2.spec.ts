import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const PASSWORD = "Phase14H2BrowserTest123";
const EMPLOYER_EMAIL = "phase13h-employer@example.com";
const CANDIDATE_EMAIL = "phase13h-candidate@example.com";
const root = path.resolve(__dirname, "../..");
const resumePath = path.join(root, "samples", "phase13h-fictional-resume.txt");
const screenshotDirectory = path.join(root, "samples", "screenshots", "phase14h2");

function screenshot(name: string) {
  fs.mkdirSync(screenshotDirectory, { recursive: true });
  return path.join(screenshotDirectory, name);
}

function apiResponse(page: Page, fragment: string, method: string, status = 200) {
  return page.waitForResponse((response) => response.url().includes(fragment) && response.request().method() === method && response.status() === status, { timeout: 240_000 });
}

async function register(page: Page, role: "candidate" | "employer", email: string) {
  await page.goto("/register/" + role);
  await page.getByLabel("Email").fill(email);
  if (role === "candidate") await page.getByLabel(/Display name/).fill("Fictional Experimental Candidate");
  else await page.getByLabel("Organization name").fill("Fictional Experimental Labs");
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByLabel("Confirm password").fill(PASSWORD);
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page).toHaveURL(new RegExp("/" + role + "$"));
}

async function login(page: Page, email: string, pathName: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(new RegExp(pathName + "$"));
}

async function selectByText(page: Page, index: number, text: string) {
  const select = page.getByRole("combobox").nth(index);
  const option = select.locator("option").filter({ hasText: text }).first();
  const value = await option.getAttribute("value");
  expect(value).toBeTruthy();
  await select.selectOption(value!);
}

test.describe.serial("Phase 14H-2 experimental frontend integration", () => {
  test.skip(process.env.PHASE14H2_EXPERIMENTAL !== "1", "Set PHASE14H2_EXPERIMENTAL=1 to run the opt-in experimental frontend flow");

  test("candidate preview opt-in, screening and integrity evidence", async ({ page }) => {
    await register(page, "employer", EMPLOYER_EMAIL);
    await page.goto("/employer/jobs");
    if (/\/login(?:\?|$)/.test(page.url())) {
      await login(page, EMPLOYER_EMAIL, "/employer");
      await page.goto("/employer/jobs");
    }
    await page.getByLabel("Job title", { exact: true }).fill("Fictional Experimental Analyst");
    await page.getByLabel("Location", { exact: true }).fill("Kathmandu");
    await page.getByLabel("Employment type", { exact: true }).fill("Full-time");
    await page.getByLabel("Job description", { exact: true }).fill("Python FastAPI PostgreSQL SQL testing and evidence review experience preferred.");
    await page.getByLabel("Status", { exact: true }).selectOption("published");
    await page.getByRole("button", { name: "Create job" }).click();
    await expect(page.getByText("Fictional Experimental Analyst", { exact: true })).toBeVisible();
    await page.getByRole("button", { name: "Sign out" }).click();

    await register(page, "candidate", CANDIDATE_EMAIL);
    await page.goto("/candidate/resumes");
    if (/\/login(?:\?|$)/.test(page.url())) {
      await login(page, CANDIDATE_EMAIL, "/candidate");
      await page.goto("/candidate/resumes");
    }
    const upload = apiResponse(page, "/api/backend/api/v1/resumes/upload", "POST", 201);
    await page.locator('input[type="file"]').setInputFiles(resumePath);
    await upload;
    await expect(page.getByRole("status")).toContainText(/Resume uploaded/i);
    const extraction = apiResponse(page, "/api/backend/api/v1/resumes/", "POST", 200);
    await page.getByRole("button", { name: "Extract" }).click();
    await extraction;
    await expect(page.getByText(/Review required/i).first()).toBeVisible({ timeout: 240_000 });

    await page.goto("/candidate/matching");
    await selectByText(page, 0, "phase13h-fictional-resume.txt");
    await selectByText(page, 1, "Fictional Experimental Analyst");
    await page.getByRole("button", { name: "Enable advanced preview" }).click();
    const screening = apiResponse(page, "/api/backend/api/v1/experimental/core-ai/screening/preview", "POST", 200);
    await page.getByRole("button", { name: "Run advanced screening" }).click();
    await screening;
    await expect(page.getByRole("heading", { name: "Advanced screening preview" })).toBeVisible();
    await expect(page.getByText(/not hiring probabilities/i).first()).toBeVisible();
    await page.screenshot({ path: screenshot("candidate-screening-desktop.png"), fullPage: true });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: screenshot("candidate-screening-mobile.png"), fullPage: true });
    await page.setViewportSize({ width: 1280, height: 900 });

    await page.goto("/candidate/review");
    await selectByText(page, 0, "phase13h-fictional-resume.txt");
    await page.getByRole("button", { name: "Enable integrity preview" }).click();
    const integrity = apiResponse(page, "/api/backend/api/v1/experimental/core-ai/integrity/preview", "POST", 200);
    await page.getByRole("button", { name: "Run CV Integrity Analysis" }).click();
    await integrity;
    await expect(page.getByRole("heading", { name: "CV Integrity Analysis" })).toBeVisible();
    await expect(page.getByText(/No fraud verdict is produced/i)).toBeVisible();
    await page.screenshot({ path: screenshot("candidate-integrity-desktop.png"), fullPage: true });
  });

  test("employer ranking and authorized integrity preview", async ({ page }) => {
    await login(page, CANDIDATE_EMAIL, "/candidate");
    await page.goto("/candidate/applications");
    await selectByText(page, 0, "phase13h-fictional-resume.txt");
    await selectByText(page, 1, "Fictional Experimental Analyst");
    await page.getByRole("button", { name: "Apply with consent" }).click();
    await page.getByRole("button", { name: "Confirm application" }).click();
    await expect(page.getByText(/submitted/i).first()).toBeVisible({ timeout: 30_000 });
    await page.getByRole("button", { name: "Sign out" }).click();

    await login(page, EMPLOYER_EMAIL, "/employer");
    await page.goto("/employer/ranking");
    await page.getByRole("button", { name: "Enable advanced ranking" }).click();
    const advancedJobSelect = page.getByRole("combobox", { name: "Job for advanced ranking" });
    await advancedJobSelect.selectOption({ label: "Fictional Experimental Analyst" });
    const ranking = apiResponse(page, "/api/backend/api/v1/experimental/core-ai/ranking/", "POST", 200);
    await page.getByRole("button", { name: "Run advanced ranking" }).click();
    await ranking;
    await expect(page.getByRole("heading", { name: "Advanced ranking preview" }).last()).toBeVisible();
    await expect(page.getByText(/not hiring probabilities/i).last()).toBeVisible();
    await page.screenshot({ path: screenshot("employer-ranking-desktop.png"), fullPage: true });
    await page.setViewportSize({ width: 390, height: 844 });
    await page.screenshot({ path: screenshot("employer-ranking-mobile.png"), fullPage: true });
    await page.setViewportSize({ width: 1280, height: 900 });

    await page.goto("/employer/review");
    await page.getByRole("button", { name: "Enable integrity preview" }).click();
    const applicationSelect = page.getByRole("combobox", { name: "Application for advanced integrity review" });
    await expect(applicationSelect.locator("option")).not.toHaveCount(1);
    await applicationSelect.selectOption({ index: 1 });
    const integrity = apiResponse(page, "/api/backend/api/v1/experimental/core-ai/integrity/preview", "POST", 200);
    await page.getByRole("button", { name: "Run CV Integrity Analysis" }).click();
    await integrity;
    await expect(page.getByRole("heading", { name: "CV Integrity Analysis" })).toBeVisible();
    await page.screenshot({ path: screenshot("employer-integrity-desktop.png"), fullPage: true });
  });

  test("experimental endpoints remain inaccessible through the BFF when unauthenticated", async ({ page }) => {
    await page.context().clearCookies();
    const response = await page.request.post("/api/backend/api/v1/experimental/core-ai/screening/preview", { data: {} });
    expect(response.status()).toBe(401);
  });
});
