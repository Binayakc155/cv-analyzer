import { expect, test } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const projectRoot = path.resolve(__dirname, "../..");
const screenshotDirectory = path.resolve(projectRoot, "samples/screenshots/phase15a/after");

function screenshot(name: string) {
  fs.mkdirSync(screenshotDirectory, { recursive: true });
  return path.join(screenshotDirectory, name);
}

async function hasNoHorizontalOverflow(page: import("@playwright/test").Page) {
  await expect(page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).resolves.toBe(true);
}

async function scrollBelowStickyNav(page: import("@playwright/test").Page, id: string) {
  await page.evaluate((sectionId) => {
    const section = document.getElementById(sectionId);
    if (!section) return;
    window.scrollTo({ top: Math.max(0, window.scrollY + section.getBoundingClientRect().top - 92), behavior: "instant" });
  }, id);
}

test("Phase 15A landing page renders the product story across required viewports", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Beyond the resume/i })).toBeVisible();
  await expect(page.locator(".landing-preview")).toBeVisible();
  await expect(page.getByRole("link", { name: "Get started", exact: true }).first()).toHaveAttribute("href", "/register");
  await expect(page.getByRole("link", { name: "Explore platform", exact: true })).toHaveAttribute("href", "#platform");
  await expect(page.getByRole("link", { name: "Sign in", exact: true }).first()).toHaveAttribute("href", "/login");

  for (const id of ["features", "platform", "integrity", "ranking", "technology", "responsible-ai", "candidate-experience", "employer-experience"]) {
    await expect(page.locator(`#${id}`)).toBeAttached();
  }

  await hasNoHorizontalOverflow(page);
  await page.screenshot({ path: screenshot("landing-v3-desktop-light.png"), fullPage: true });
  await scrollBelowStickyNav(page, "integrity");
  await page.screenshot({ path: screenshot("landing-v3-integrity.png"), fullPage: false });
  await scrollBelowStickyNav(page, "platform");
  await page.screenshot({ path: screenshot("landing-v3-screening.png"), fullPage: false });
  await scrollBelowStickyNav(page, "ranking");
  await page.screenshot({ path: screenshot("landing-v3-ranking.png"), fullPage: false });

  const themeButton = page.getByRole("button", { name: /Use dark theme|Use light theme/ });
  if (await themeButton.getAttribute("aria-label") === "Use dark theme") {
    await themeButton.click();
  }
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.screenshot({ path: screenshot("landing-v3-desktop-dark.png"), fullPage: true });

  for (const [width, height, filename] of [
    [1280, 900, "landing-v3-1280.png"],
    [768, 900, "landing-v3-tablet.png"],
    [390, 844, "landing-v3-mobile-390.png"],
    [360, 844, "landing-v3-mobile-360.png"],
  ] as const) {
    await page.setViewportSize({ width, height });
    await page.goto("/");
    await hasNoHorizontalOverflow(page);
    await expect(page.getByRole("heading", { name: /Beyond the resume/i })).toBeVisible();
    await expect(page.locator(".landing-preview")).toBeVisible();
    await page.screenshot({ path: screenshot(filename), fullPage: true });
  }

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const openNavigation = page.getByRole("button", { name: "Open navigation" });
  await openNavigation.click();
  const mobileNavigation = page.getByRole("navigation", { name: "Mobile navigation" });
  await expect(mobileNavigation).toBeVisible();
  await expect(mobileNavigation.getByRole("link", { name: "Technology", exact: true })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(mobileNavigation).toBeHidden();
  await expect(openNavigation).toBeFocused();

  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.reload();
  await expect(page.locator(".landing-preview")).toHaveCSS("animation-duration", /^(0s|0\.01ms|1e-05s)$/);
  await hasNoHorizontalOverflow(page);
});
