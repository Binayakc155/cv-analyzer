import { expect, test } from "@playwright/test";

test("pending registration shows email instructions instead of requiring a token", async ({ page }) => {
  await page.goto("/verify-email?status=pending");
  await expect(page.getByText(/Check your email for a confirmation link/i)).toBeVisible();
  await expect(page.getByText(/missing a token/i)).not.toBeVisible();
});
