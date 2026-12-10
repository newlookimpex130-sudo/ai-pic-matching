import { expect, test } from "@playwright/test";

test("shows a configuration message instead of pretending Google is connected", async ({ page }) => {
  await page.route("**/api/v1/**", async (route) => {
    const url = route.request().url();
    if (url.includes("/auth/status")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ connected: false, configured: false, message: "Google OAuth credentials are not configured on the server." }),
      });
    }
    if (url.includes("/csrf")) {
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ csrf_token: "test-csrf" }) });
    }
    return route.fulfill({ status: 200, contentType: "application/json", body: "{}" });
  });
  await page.goto("/dashboard");
  await expect(page.getByText(/Google OAuth credentials are not configured/)).toBeVisible();
  await expect(page.getByRole("link", { name: /Connect Google Drive/ })).toHaveCount(0);
});

test("camera permission failure is reported clearly", async ({ page }) => {
  await page.route("**/api/v1/**", async (route) => {
    const url = route.request().url();
    if (url.includes("/auth/status")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ connected: true, configured: true, email: "test@example.com" }),
      });
    }
    if (url.includes("/csrf")) {
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ csrf_token: "test-csrf" }) });
    }
    if (url.includes("/drive/folders?")) {
      return route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ items: [{ id: "folder-1", name: "Wedding Album", mimeType: "application/vnd.google-apps.folder" }] }),
      });
    }
    if (url.includes("/folders/folder-1/images")) {
      return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [] }) });
    }
    return route.fulfill({ status: 200, contentType: "application/json", body: "{}" });
  });

  await page.addInitScript(() => {
    Object.defineProperty(navigator, "mediaDevices", {
      configurable: true,
      value: {
        getUserMedia: () => Promise.reject(new DOMException("denied", "NotAllowedError")),
      },
    });
  });

  await page.goto("/dashboard");
  await page.getByRole("button", { name: "Select" }).click();
  await page.getByRole("button", { name: "Use camera" }).click();
  await expect(page.getByText(/Camera permission was denied/)).toBeVisible();
});

test("invalid OAuth state has clear recovery and retry", async ({ page }) => {
  await page.route("**/api/v1/**", async (route) => {
    if (route.request().url().includes("/auth/status")) return route.fulfill({ json: { connected: false, configured: true } });
    if (route.request().url().includes("/csrf")) return route.fulfill({ json: { csrf_token: "test" } });
    return route.fulfill({ json: {} });
  });
  await page.goto("/dashboard?error=invalid_oauth_state");
  await expect(page.getByText("Your Google authorization session expired. Please start again.")).toBeVisible();
  await expect(page.getByRole("link", { name: "Retry" })).toHaveAttribute("href", "/api/v1/auth/google/start");
});

test("offers easy setup and advanced Google Cloud guide", async ({ page }) => {
  await page.route("**/api/v1/**", async (route) => {
    if (route.request().url().includes("/auth/status")) return route.fulfill({ json: { connected: false, configured: true } });
    if (route.request().url().includes("/csrf")) return route.fulfill({ json: { csrf_token: "test" } });
    return route.fulfill({ json: {} });
  });
  await page.goto("/dashboard");
  await expect(page.getByRole("link", { name: /Connect with Google/ })).toHaveAttribute("href", "/api/v1/auth/google/start");
  await page.getByRole("button", { name: /Use your own Google Cloud credentials/ }).click();
  await expect(page.getByText(/Google Cloud setup/)).toBeVisible();
  await expect(page.getByRole("button", { name: /Validate credentials/ })).toBeDisabled();
});
