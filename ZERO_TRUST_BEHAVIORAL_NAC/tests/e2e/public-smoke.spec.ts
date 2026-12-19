import { expect, test } from "@playwright/test";

test("participant portal presents the privacy notice without a session", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Participant Portal" })).toBeVisible();
  await expect(page.getByText(/No typed text, password, OTP/i)).toBeVisible();
  await expect(page.getByRole("link", { name: "Sign in securely" })).toHaveAttribute(
    "href",
    "/api/v1/auth/login",
  );
  await expect(page.getByRole("checkbox")).toBeDisabled();
});

test("administrator dashboard denies anonymous operational access", async ({ page }) => {
  await page.goto("/admin/");

  await expect(page.getByRole("heading", { name: "Operations dashboard" })).toBeVisible();
  await expect(page.getByRole("status")).toContainText(
    "No administrator session is available",
  );
  await expect(page.getByRole("link", { name: "Sign in securely" })).toHaveAttribute(
    "href",
    "/api/v1/auth/login?return_path=/admin/",
  );
});

test("protected resource fails closed without a session cookie", async ({ request }) => {
  const response = await request.get("/protected/documents/");

  expect(response.status()).toBe(403);
  await expect(response.text()).resolves.toContain("session cookie required");
});

test("edge responses include the baseline browser security headers", async ({ request }) => {
  for (const path of ["/", "/admin/", "/protected/documents/"]) {
    const response = await request.get(path);
    const headers = response.headers();

    expect(headers["content-security-policy"]).toContain("default-src 'self'");
    expect(headers["x-frame-options"]).toBe("DENY");
    expect(headers["x-content-type-options"]).toBe("nosniff");
    expect(headers["referrer-policy"]).toBe("no-referrer");
    expect(headers["permissions-policy"]).toContain("camera=()");
  }
});

test("BFF login starts a Keycloak authorization-code flow with PKCE state", async ({ request }) => {
  const response = await request.get("/api/v1/auth/login", { maxRedirects: 0 });
  const location = response.headers()["location"];

  expect(response.status()).toBe(302);
  expect(location).toContain("/protocol/openid-connect/auth?");
  expect(location).toContain("response_type=code");
  expect(location).toContain("code_challenge_method=S256");
  expect(location).toContain("state=");
  expect(location).toContain("nonce=");
});

test("BFF sign-in route renders the Keycloak login form", async ({ page }) => {
  await page.goto("/api/v1/auth/login");

  await expect(page).toHaveURL(/\/idp\/realms\/[^/]+\/protocol\/openid-connect\/auth/);
  await expect(page.locator("#username")).toBeVisible();
  await expect(page.locator("#password")).toBeVisible();
});

test("BFF callback rejects an unknown state before exchanging a code", async ({ request }) => {
  const response = await request.get(
    "/api/v1/auth/callback?code=untrusted-code&state=unknown-state",
  );

  expect(response.status()).toBe(401);
  await expect(response.text()).resolves.toContain("invalid or expired OIDC state");
});
