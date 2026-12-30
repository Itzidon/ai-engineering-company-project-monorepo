import { test, expect } from "@playwright/test";

for (const viewport of [
  { width: 1440, height: 900 },
  { width: 390, height: 844 },
  { width: 320, height: 740 },
]) {
  test(`Human confirmation ${viewport.width}px`, async ({ page }) => {
    test.setTimeout(60000);
    await page.setViewportSize(viewport);

    page.on("pageerror", error => {
      console.log("BROWSER ERROR:", error.message.slice(0, 180));
    });

    const supplier = {
      id: 999,
      name: "Proveedor Demo NIST",
      country: "USA",
      categories: ["carne"],
      rate_per_unit: 7.5,
      currency: "USD",
      status: "active",
      updated_at: "2026-12-01T10:00:00Z",
    };

    let changes = 0;

    await page.route(
      url => url.pathname === "/api/suppliers" ||
             url.pathname.startsWith("/api/suppliers/"),
      async route => {
      console.log("MOCK:", route.request().method(), new URL(route.request().url()).pathname);
      const request = route.request();

      if (request.method() === "GET") {
        await route.fulfill({ json: [supplier] });
        return;
      }

      if (
        request.method() === "PATCH" &&
        request.url().endsWith("/999/status")
      ) {
        changes++;
        supplier.status = request.postDataJSON().status;
        await route.fulfill({ json: supplier });
        return;
      }

      await route.abort();
    });

    await page.route("**/telemetry/**", route =>
      route.fulfill({ status: 204 })
    );

    
    // NIST isolated authentication simulation
    await page.route("**/auth/login", async route => {
      await route.fulfill({
        status: 200,
        json: {
          access_token: "nist-synthetic-test-token",
          token_type: "bearer"
        }
      });
    });

    await page.route("**/auth/me", async route => {
      await route.fulfill({
        status: 200,
        json: { id: 999, email: "demo@example.com" }
      });
    });
    await page.goto("http://127.0.0.1:3001/login");

    await page.locator("#email").fill("demo@example.com");
    await page.locator("#password").fill("SyntheticTestOnly123!");

    await page.locator('button[type="submit"]').click();

    await expect(page).toHaveURL(/\/suppliers/, {
      timeout: 15000
    });

    console.log("PASS: Simulated login completed");


    const card = page.locator("article").filter({
      hasText: "Proveedor Demo NIST",
    });

    await expect(card).toBeVisible({ timeout: 20000 });

    const suspend = card.getByRole("button", {
      name: "Suspender",
      exact: true,
    });

    const dialogPromise = page.waitForEvent("dialog");
    const clickPromise = suspend.click();

    const dialog = await dialogPromise;
    const message = dialog.message();
    await dialog.dismiss();
    await clickPromise;

    expect(message).toContain("Proveedor Demo NIST");
    expect(changes).toBe(0);

    await expect(
      card.getByText("Activo", { exact: true })
    ).toBeVisible();

    page.once("dialog", dialog => dialog.accept());

    await suspend.click();

    await expect(
      card.getByText("Suspendido", { exact: true })
    ).toBeVisible();

    expect(changes).toBe(1);

    page.once("dialog", dialog => dialog.accept());

    await card.getByRole("button", {
      name: "Activar",
      exact: true,
    }).click();

    await expect(
      card.getByText("Activo", { exact: true })
    ).toBeVisible();

    expect(changes).toBe(2);
  });
}
