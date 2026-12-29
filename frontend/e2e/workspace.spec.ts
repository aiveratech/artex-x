import { expect, test } from "@playwright/test";

test("register, create project, enforce scope, register asset, queue and cancel task", async ({ page }) => {
  const email = `e2e-${Date.now()}@example.test`;
  const password = "Artex-X-E2E-Password-2026!";

  await page.goto("/");
  await page.getByRole("heading", { name: "Sign in to ARTEX-X" }).waitFor();
  await page.getByRole("button", { name: "Create account" }).click();
  await page.getByLabel("Email address").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Create account", exact: true }).click();

  await expect(page.getByRole("heading", { name: "Signed in" })).toBeVisible();
  await page.getByLabel("Project name").fill("E2E authorized workspace");
  await page.getByLabel("Description (optional)").fill("Automated browser validation");
  await page.getByRole("button", { name: "Create project", exact: true }).click();
  await expect(page.getByRole("button", { name: /E2E authorized workspace/ })).toBeVisible();

  await page.getByLabel("Approved scope entries").fill("example.test\n*.example.test");
  await page.getByLabel("Approval / contract reference").fill("E2E-APPROVAL-001");
  const expiry = new Date(Date.now() + 7 * 24 * 60 * 60 * 1000);
  const localExpiry = new Date(expiry.getTime() - expiry.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
  await page.getByLabel("Authorization expires").fill(localExpiry);
  await page.getByLabel(/I confirm I have explicit permission/).check();
  await page.getByRole("button", { name: "Save authorization" }).click();
  await expect(page.getByText("E2E-APPROVAL-001")).toBeVisible();

  await page.getByLabel("Asset identifier").fill("outside.invalid");
  await page.getByRole("button", { name: "Register asset" }).click();
  await expect(page.locator(".feedback.error")).toContainText("outside the approved scope");

  await page.getByLabel("Asset identifier").fill("app.example.test");
  await page.getByRole("button", { name: "Register asset" }).click();
  await expect(page.getByText("app.example.test", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: "Add to queue" }).click();
  await expect(page.getByText("Task queued.", { exact: false })).toBeVisible();
  await expect(page.getByText("QUEUED", { exact: true })).toBeVisible();

  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Cancel queued task" }).click();
  await expect(page.getByText("CANCELLED", { exact: true })).toBeVisible();

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("heading", { name: "Sign in to ARTEX-X" })).toBeVisible();
});
