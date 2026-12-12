import { test, expect } from "@playwright/test";

test("full DecisionOS light-theme browser E2E workflow", async ({ page }) => {
  const consoleErrors: string[] = [];
  const pageErrors: string[] = [];
  const server5xx: string[] = [];

  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => pageErrors.push(err.message));
  page.on("response", (res) => {
    if (res.status() >= 500) server5xx.push(`${res.status()} ${res.url()}`);
  });

  const unique = Math.random().toString(36).slice(2, 8);
  const email = `pw_e2e_${unique}@audit.example`;

  // 1. Register isolated org
  await page.goto("/register");
  await page.getByPlaceholder("Alex Morgan").fill("Playwright QA");
  await page.getByPlaceholder("Northwind Retail Group").fill(`PW Retail ${unique}`);
  await page.getByPlaceholder("alex@northwind.com").fill(email);
  await page.getByPlaceholder("••••••••").fill("StrongPass123!");
  await page.getByRole("button", { name: /Launch Workspace/i }).click();

  await page.waitForURL("**/dashboard", { timeout: 20_000 });

  // Verify light theme canvas background (#F8FAFC -> rgb(248, 250, 252))
  const bgColor = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  expect(bgColor).toBe("rgb(248, 250, 252)");

  // 2. Load Demo Dataset & wait for seeded badge + data before navigating
  await page.getByRole("button", { name: /Load Demo Retail Dataset/i }).click();
  await expect(page.getByText("Demo Data Active")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText(/Stockout Risk Watchlist/i)).toBeVisible({ timeout: 20_000 });
  await page.getByRole("button", { name: "Last 7 Days" }).click();
  await page.getByRole("button", { name: "Last 30 Days" }).click();

  // 3. AI Analyst -> Verified SQL Analysis + View Table toggle + Live NL Question
  await page.getByRole("link", { name: "AI Analyst", exact: true }).click();
  await page.waitForURL("**/analyst");
  await page.getByText("Top 5 Selling Products by Revenue").click();
  await expect(page.getByRole("button", { name: /View Table/i })).toBeVisible({ timeout: 15_000 });
  await page.getByRole("button", { name: /View Table/i }).click();

  // Also run a real natural-language Gemini query in the browser
  await page.getByPlaceholder(/Ask a question about sales/i).fill("Show sales performance by warehouse");
  await page.getByRole("button", { name: /^Ask$/ }).click();
  await expect(page.getByText(/San Francisco Hub/i).first()).toBeVisible({ timeout: 30_000 });

  // 4. Inventory Intelligence -> Catalog + Stockout Predictions
  await page.getByRole("link", { name: "Inventory Intelligence" }).click();
  await page.waitForURL("**/inventory");
  await expect(page.getByText("ProNoise ANC Headphones")).toBeVisible({ timeout: 15_000 });
  await page.getByRole("button", { name: /Stockout Predictions & ML Forecast/i }).click();
  await expect(page.getByText(/Model Limitation:/i).first()).toBeVisible({ timeout: 10_000 });

  // 5. Logistics -> Select Top 5 + Optimize Route
  await page.getByRole("link", { name: "Logistics" }).click();
  await page.waitForURL("**/logistics");
  await page.getByRole("button", { name: "Select Top 5" }).click();
  await page.getByRole("button", { name: /Generate & Save Optimized Route/i }).click();
  await expect(page.getByText(/Original vs Optimized Route Comparison/i)).toBeVisible({ timeout: 20_000 });

  // 6. Purchase Orders -> Approve pending demo PO
  await page.getByRole("link", { name: "Purchase Orders" }).click();
  await page.waitForURL("**/orders");
  await expect(page.getByText("PO-DEMO-5001")).toBeVisible({ timeout: 15_000 });
  await page.getByRole("button", { name: "Approve" }).first().click();
  await page.getByRole("button", { name: /Confirm approve/i }).click();
  await expect(page.getByText("Approved").first()).toBeVisible({ timeout: 15_000 });

  // 7. Agent Memory Center -> Run 01 vs Run 02 Demo
  await page.getByRole("link", { name: "Agent Memory" }).click();
  await page.waitForURL("**/memory");
  await page.getByRole("button", { name: /Execute Run 01/i }).click();
  await expect(page.getByText(/RUN 01 — Baseline/i)).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText(/RUN 02 — Memory-Guided/i)).toBeVisible({ timeout: 20_000 });
  await expect(page.getByText(/What Changed & Why/i)).toBeVisible({ timeout: 10_000 });

  // 8. Visit Agents, Data Sources, Settings, Team, Integrations + Mobile viewport
  for (const path of ["/agents", "/data-sources", "/settings", "/settings/team", "/settings/integrations"]) {
    await page.goto(path, { waitUntil: "networkidle" });
  }

  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/dashboard", { waitUntil: "networkidle" });
  const overflowX = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2);
  expect(overflowX).toBe(false);

  expect(pageErrors).toEqual([]);
  expect(server5xx).toEqual([]);
  expect(consoleErrors).toEqual([]);
});
