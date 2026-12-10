import { expect, test } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const projectRoot = path.resolve(__dirname, "../..");
const screenshotDirectory = path.resolve(projectRoot, process.env.PHASE_SCREENSHOT_DIR ?? "samples/screenshots/phase13i_d");

function screenshot(name: string) {
  fs.mkdirSync(screenshotDirectory, { recursive: true });
  return path.join(screenshotDirectory, name);
}

test("Phase 13I-D landing navigation, CTA paths, themes and reduced motion", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /AI-powered resume analysis/i })).toBeVisible();
  const navigationMetrics = await page.evaluate(() => {
    const navigation = performance.getEntriesByType("navigation")[0] as PerformanceNavigationTiming | undefined;
    const paint = performance.getEntriesByName("first-contentful-paint")[0];
    return {
      domContentLoadedMs: navigation ? Math.round(navigation.domContentLoadedEventEnd) : null,
      loadEventMs: navigation ? Math.round(navigation.loadEventEnd) : null,
      transferSizeBytes: navigation?.transferSize ?? null,
      firstContentfulPaintMs: paint ? Math.round(paint.startTime) : null,
    };
  });
  console.log(`[phase13i-d] landing performance ${JSON.stringify(navigationMetrics)}`);
  await expect(page.getByRole("link", { name: "For candidates", exact: true })).toHaveAttribute("href", "/register/candidate");
  await expect(page.getByRole("link", { name: "For employers", exact: true })).toHaveAttribute("href", "/register/employer");

  await page.setViewportSize({ width: 390, height: 844 });
  await page.screenshot({ path: screenshot("landing-mobile-light.png"), fullPage: true });
  await page.getByRole("button", { name: "Open navigation" }).click();
  const mobileNavigation = page.getByRole("navigation", { name: "Mobile navigation" });
  await expect(mobileNavigation).toBeVisible();
  await expect(mobileNavigation.getByRole("link", { name: "Features", exact: true })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(mobileNavigation).toBeHidden();
  await expect(page.getByRole("button", { name: "Open navigation" })).toBeFocused();

  await page.getByRole("button", { name: "Use dark theme" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.screenshot({ path: screenshot("landing-desktop-dark.png"), fullPage: true });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.reload();
  const reducedMotionDuration = await page.locator(".landing-preview").evaluate((element) => getComputedStyle(element).animationDuration);
  expect(["0s", "0.01ms", "1e-05s"]).toContain(reducedMotionDuration);
  await expect(page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).resolves.toBe(true);

  for (const width of [360, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: width < 600 ? 844 : 900 });
    await expect(page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).resolves.toBe(true);
  }
});
