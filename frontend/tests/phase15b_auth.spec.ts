import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const PASSWORD = "Phase13HBrowserTest123";
const CANDIDATE_EMAIL = "phase13h-candidate@example.com";
const EMPLOYER_EMAIL = "phase13h-employer@example.com";
const ADMIN_EMAIL = "phase13h-admin@example.com";
const projectRoot = path.resolve(__dirname, "../..");
const screenshotDirectory = path.resolve(projectRoot, process.env.PHASE15B_SCREENSHOT_DIR ?? "samples/screenshots/phase15b/after");

function screenshot(name: string) {
  fs.mkdirSync(screenshotDirectory, { recursive: true });
  return path.join(screenshotDirectory, name);
}

async function assertNoHorizontalOverflow(page: Page) {
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
  expect(overflow, `horizontal overflow at ${await page.evaluate(() => window.innerWidth)}px`).toBe(false);
}

async function login(page: Page, email: string, expectedPath: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(new RegExp(`${expectedPath}$`));
}

async function ensureFixtureAccount(page: Page, role: "candidate" | "employer", email: string) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  const destination = new RegExp(`/${role}$`);
  try {
    await expect(page).toHaveURL(destination, { timeout: 8_000 });
    return;
  } catch {
    await page.goto(`/register/${role}`);
    await page.getByLabel("Email").fill(email);
    if (role === "candidate") await page.getByLabel(/Display name/).fill("Fictional Phase 15B Candidate");
    else await page.getByLabel("Organization name").fill("Fictional Phase 15B Organization");
    await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
    await page.getByLabel("Confirm password").fill(PASSWORD);
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page).toHaveURL(destination);
  }
}

test.describe.serial("Phase 15B premium authentication", () => {
  test("auth routes render responsively and support theme switching", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    for (const [route, name] of [["/login", "login-desktop-dark.png"], ["/register", "register-desktop-dark.png"], ["/register/candidate", "register-candidate-desktop-dark.png"], ["/register/employer", "register-employer-desktop-dark.png"]] as const) {
      await page.goto(route);
      await expect(page.locator("main")).toBeVisible();
      await page.getByRole("button", { name: "Use dark theme" }).click();
      await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
      await assertNoHorizontalOverflow(page);
      await page.screenshot({ path: screenshot(name), fullPage: true });
      await page.getByRole("button", { name: "Use light theme" }).click();
    }

    for (const width of [1280, 768, 390, 360]) {
      await page.setViewportSize({ width, height: width < 600 ? 844 : 900 });
      await page.goto("/login");
      await assertNoHorizontalOverflow(page);
      await expect(page.getByRole("heading", { name: "Welcome back" })).toBeVisible();
    }
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/login");
    await page.screenshot({ path: screenshot("login-mobile-light.png"), fullPage: true });
    await page.goto("/register");
    await page.screenshot({ path: screenshot("register-mobile-light.png"), fullPage: true });
  });

  test("role selection and keyboard-accessible controls preserve route contracts", async ({ page }) => {
    await page.goto("/register");
    const roleGroup = page.getByRole("radiogroup", { name: "Account type" });
    await expect(roleGroup).toBeVisible();
    const candidate = page.getByRole("radio").nth(0);
    const employer = page.getByRole("radio").nth(1);
    await expect(candidate).toHaveAttribute("aria-checked", "true");
    await employer.focus();
    await page.keyboard.press("Enter");
    await expect(employer).toHaveAttribute("aria-checked", "true");
    await expect(page.getByRole("link", { name: /Continue as employer/i })).toHaveAttribute("href", "/register/employer");
    await page.keyboard.press("Tab");
    await expect(page.getByRole("link", { name: /Sign in/i })).toBeVisible();
  });

  test("auth routes do not emit theme hydration mismatches", async ({ page }) => {
    const hydrationMessages: string[] = [];
    page.on("console", (message) => {
      if (message.type() === "error" && /hydration|did not match|server rendered|client rendered/i.test(message.text())) {
        hydrationMessages.push(message.text());
      }
    });
    page.on("pageerror", (error) => {
      if (/hydration|did not match|server rendered|client rendered/i.test(error.message)) hydrationMessages.push(error.message);
    });

    for (const route of ["/login", "/forgot-password", "/verify-email", "/reset-password", "/reset-password?provider=supabase"]) {
      await page.goto(route);
      await expect(page.locator("main")).toBeVisible();
      await expect(page.getByRole("button", { name: /Use (dark|light) theme/ })).toBeVisible();
    }

    expect(hydrationMessages, hydrationMessages.join("\n")).toEqual([]);
  });

  test("validation, server error presentation and safe password controls work", async ({ page }) => {
    await page.goto("/login");
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page.getByRole("alert").filter({ hasText: /valid email|password/i }).first()).toBeVisible();
    await page.screenshot({ path: screenshot("validation-login.png"), fullPage: true });

    await page.goto("/register/candidate");
    await page.getByLabel("Email").fill("fictional-validation@example.com");
    await page.getByLabel(/Display name/).fill("Fictional Validation Candidate");
    await page.getByLabel("Password", { exact: true }).fill("short");
    await page.getByLabel("Confirm password").fill("different");
    await page.getByRole("button", { name: "Create account" }).click();
    await expect(page.getByRole("alert").filter({ hasText: /12 characters|match/i }).first()).toBeVisible();
    await page.screenshot({ path: screenshot("validation-register.png"), fullPage: true });
  });

  test("candidate, employer and administrator sessions use existing protected redirects", async ({ page }) => {
    await ensureFixtureAccount(page, "candidate", CANDIDATE_EMAIL);
    await expect(page.getByRole("button", { name: "Sign out" })).toBeVisible();
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page).toHaveURL(/\/login(?:\?.*)?$/);

    await ensureFixtureAccount(page, "employer", EMPLOYER_EMAIL);
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page).toHaveURL(/\/login(?:\?.*)?$/);

    await login(page, ADMIN_EMAIL, "/admin");
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page).toHaveURL(/\/login(?:\?.*)?$/);

    await page.goto("/login");
    await page.getByLabel("Email").fill("not-a-real-account@example.com");
    await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page.getByRole("alert").filter({ hasText: /invalid|unable|credentials/i })).toBeVisible();
  });
});
