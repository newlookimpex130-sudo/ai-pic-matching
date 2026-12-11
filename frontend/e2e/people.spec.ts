import { expect, test } from "@playwright/test";

test("People corrections call session APIs and Undo", async ({ page }) => {
  const calls: { method: string; url: string; body: string }[] = [];
  const member = (id: string, name: string) => ({ image_id: id, name, face_index: 0, x: 0, y: 0, w: 10, h: 10, image_url: `/x/${id}` });
  const clusters = [
    { id: "person_001", name: null, title: "Person 1", photo_count: 2, member_count: 2, representative_image_url: "/x/a", representative: member("a", "a.jpg"), members: [member("a", "a.jpg"), member("b", "b.jpg")] },
    { id: "person_002", name: null, title: "Person 2", photo_count: 1, member_count: 1, representative_image_url: "/x/c", representative: member("c", "c.jpg"), members: [member("c", "c.jpg")] },
  ];

  await page.route("**/api/v1/**", async (route) => {
    const request = route.request(); const url = request.url(); const method = request.method();
    if (method === "POST" && url.includes("/scan")) {
      calls.push({ method, url, body: request.postData() || "" });
      if (url.endsWith("/api/v1/scan")) return route.fulfill({ json: { job_id: "job-1" } });
      return route.fulfill({ json: { ok: true } });
    }
    if (url.includes("/auth/status")) return route.fulfill({ json: { connected: true, configured: true, email: "test@example.com" } });
    if (url.includes("/csrf")) return route.fulfill({ json: { csrf_token: "test" } });
    if (url.includes("/drive/folders/folder/images")) return route.fulfill({ json: { items: [], next_page_token: null } });
    if (url.includes("/drive/folders")) return route.fulfill({ json: { items: [{ id: "folder", name: "Test", mimeType: "application/vnd.google-apps.folder" }], next_page_token: null } });
    if (url.includes("/selfie") && method === "POST") return route.fulfill({ json: { selfie_id: "selfie", face_detected: true, width: 1, height: 1, quality: { passed: true, issues: [] }, preview_url: "/x/selfie" } });
    if (url.includes("/scan/job-1/results")) return route.fulfill({ json: { items: [], total: 0 } });
    if (url.includes("/scan/job-1/people")) return route.fulfill({ json: { items: clusters, total: clusters.length } });
    if (url.includes("/scan/job-1")) return route.fulfill({ json: { job_id: "job-1", state: "completed", total_images: 1, processed_images: 1, remaining_images: 0, percent: 100, faces_detected: 3, matching_photos: 0, failed_images: 0, message: null, started_at: null, finished_at: null } });
    return route.fulfill({ contentType: "image/png", body: Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=", "base64") });
  });

  await page.goto("/dashboard");
  await page.getByRole("button", { name: "Select" }).first().click();
  await page.locator("#selfie-file").setInputFiles({ name: "selfie.png", mimeType: "image/png", buffer: Buffer.alloc(100) });
  await page.getByRole("button", { name: /Start scanning/ }).click();
  await expect(page.getByText("Person 1")).toBeVisible();

  await page.getByText("Person 1").click();
  await page.getByLabel("Collection name").fill("Team");
  await page.getByRole("button", { name: "Rename" }).click();

  await page.getByRole("button", { name: "Split" }).first().click();
  await page.getByRole("button", { name: /Remove \/ exclude/ }).first().click();
  await page.getByLabel("Assign match 1").selectOption("person_002");
  await page.getByLabel("Merge destination").selectOption("person_002");
  await page.getByRole("button", { name: "Merge", exact: true }).click();
  await page.getByRole("button", { name: "Remove collection" }).click();
  await page.getByRole("button", { name: "Undo" }).click();

  const correctionUrls = calls.filter((call) => call.url.includes("people")).map((call) => call.url);
  expect(correctionUrls.some((url) => url.endsWith("person_001/rename"))).toBe(true);
  expect(correctionUrls.some((url) => url.endsWith("person_001/merge"))).toBe(true);
  expect(correctionUrls.some((url) => url.endsWith("person_001/split"))).toBe(true);
  expect(correctionUrls.some((url) => url.includes("person_001/member/0/remove"))).toBe(true);
  expect(correctionUrls.some((url) => url.includes("person_001/member/0/assign"))).toBe(true);
  expect(correctionUrls.some((url) => url.endsWith("person_002/remove"))).toBe(true);
  expect(correctionUrls.some((url) => url.endsWith("people/undo"))).toBe(true);

  const rename = calls.find((call) => call.url.endsWith("person_001/rename"));
  expect(JSON.parse(rename?.body || "{}").name).toBe("Team");
  const merge = calls.find((call) => call.url.endsWith("person_001/merge"));
  expect(JSON.parse(merge?.body || "{}").target_id).toBe("person_002");
  const assign = calls.find((call) => call.url.includes("member/0/assign"));
  expect(JSON.parse(assign?.body || "{}").target_id).toBe("person_002");
});
