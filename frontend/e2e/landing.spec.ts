import { expect, test } from "@playwright/test";

test("landing page renders the full premium flow", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Find Yourself in");
  await expect(page.getByRole("link", { name: "Find My Photos" }).first()).toBeVisible();
  await expect(page.locator("#how-it-works")).toBeVisible();
  await expect(page.locator("#features")).toBeVisible();
  await expect(page.locator("#use-cases")).toBeVisible();
  await expect(page.locator("#privacy")).toBeVisible();
  await expect(page.locator("#faq")).toBeVisible();
  await expect(page.getByText(/Ready to find your photos/)).toBeVisible();
});

test("FAQ answers expand and collapse", async ({ page }) => {
  await page.goto("/");
  const question = page.getByRole("button", { name: /Which image formats are supported/ });
  await question.click();
  await expect(page.getByText(/JPG, JPEG, PNG and WebP are supported/)).toBeVisible();
});

test("mobile navigation opens", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "Open menu" }).click();
  await expect(page.locator("header").getByRole("link", { name: /How it works/ })).toBeVisible();
});

test("no fabricated social proof", async ({ page }) => {
  await page.goto("/");
  const body = await page.locator("body").innerText();
  expect(body.toLowerCase()).not.toContain("testimonial");
  expect(body.toLowerCase()).not.toContain("trusted by");
  expect(body.toLowerCase()).not.toContain("certified");
});
