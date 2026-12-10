import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const PASSWORD = "Phase13HBrowserTest123";
const CANDIDATE_EMAIL = "phase13h-candidate@example.com";
const projectRoot = path.resolve(__dirname, "../..");
const screenshotDirectory = path.resolve(projectRoot, process.env.PHASE_SCREENSHOT_DIR ?? "samples/screenshots/phase13i_g");

function screenshot(name: string) {
  fs.mkdirSync(screenshotDirectory, { recursive: true });
  return path.join(screenshotDirectory, name);
}

async function loginCandidate(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(CANDIDATE_EMAIL);
  await page.getByLabel("Password", { exact: true }).fill(PASSWORD);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page).toHaveURL(/\/candidate$/);
}

test.describe.serial("Phase 13I-G motion refinement", () => {
  test("public controls use purposeful motion and honor reduced motion", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: /AI-powered resume analysis/i })).toBeVisible();
    const buttonMotion = await page.getByRole("link", { name: "For candidates" }).evaluate((element) => {
      const style = getComputedStyle(element);
      return { properties: style.transitionProperty, duration: style.transitionDuration };
    });
    expect(buttonMotion.properties).toContain("transform");
    expect(buttonMotion.duration).not.toBe("0s");
    await page.screenshot({ path: screenshot("landing-motion-light.png"), fullPage: true });

    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.reload();
    const reducedMotion = await page.locator(".landing-preview").evaluate((element) => {
      const style = getComputedStyle(element);
      return { animationDuration: style.animationDuration, transitionDuration: style.transitionDuration };
    });
    expect(["0s", "0.01ms", "1e-05s"]).toContain(reducedMotion.animationDuration);
    expect(["0s", "0.01ms", "1e-05s"]).toContain(reducedMotion.transitionDuration);
    await page.screenshot({ path: screenshot("landing-motion-reduced.png"), fullPage: true });
  });

  test("authenticated navigation and resume upload feedback remain keyboard-safe", async ({ page }) => {
    await loginCandidate(page);
    await page.goto("/candidate/resumes");
    const dropzone = page.locator(".upload-dropzone");
    await expect(dropzone).toBeVisible();
    const dropzoneMotion = await dropzone.evaluate((element) => {
      const style = getComputedStyle(element);
      return { properties: style.transitionProperty, duration: style.transitionDuration };
    });
    expect(dropzoneMotion.properties).toContain("border-color");
    expect(dropzoneMotion.properties).toContain("transform");
    expect(dropzoneMotion.duration).not.toBe("0s");
    await page.screenshot({ path: screenshot("candidate-upload-motion-light.png"), fullPage: true });

    await page.setViewportSize({ width: 390, height: 844 });
    const navigationTrigger = page.getByRole("button", { name: "Open navigation" });
    await navigationTrigger.click();
    const drawerMotion = await page.locator("#primary-navigation").evaluate((element) => {
      const style = getComputedStyle(element);
      return { properties: style.transitionProperty, duration: style.transitionDuration };
    });
    expect(drawerMotion.properties).toContain("transform");
    expect(drawerMotion.duration).not.toBe("0s");
    await page.keyboard.press("Escape");
    await expect(navigationTrigger).toBeFocused();

    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.reload();
    const reducedDrawerMotion = await page.locator("#primary-navigation").evaluate((element) => getComputedStyle(element).transitionDuration);
    expect(["0s", "0.01ms", "1e-05s"]).toContain(reducedDrawerMotion);
    await page.screenshot({ path: screenshot("candidate-upload-motion-reduced.png"), fullPage: true });
  });
});
