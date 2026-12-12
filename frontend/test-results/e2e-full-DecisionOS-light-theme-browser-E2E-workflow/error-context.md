# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: e2e.spec.ts >> full DecisionOS light-theme browser E2E workflow
- Location: tests\e2e.spec.ts:3:1

# Error details

```
Test timeout of 60000ms exceeded.
```

```
Error: expect(locator).toBeVisible() failed

Locator: getByText('PO-DEMO-5001')
Expected: visible
Error: element(s) not found

Call log:
  - Expect "toBeVisible" getByText('PO-DEMO-5001') with timeout 15000ms
  - waiting for getByText('PO-DEMO-5001')
  - Test timeout of 60000ms exceeded.

```

```yaml
- complementary:
  - img
  - text: DecisionOS Ask. Analyse. Predict. Act.
  - navigation:
    - link "Overview":
      - /url: /dashboard
      - img
      - text: Overview
    - link "AI Analyst":
      - /url: /analyst
      - img
      - text: AI Analyst
    - link "Inventory Intelligence":
      - /url: /inventory
      - img
      - text: Inventory Intelligence
    - link "Logistics":
      - /url: /logistics
      - img
      - text: Logistics
    - link "Purchase Orders":
      - /url: /orders
      - img
      - text: Purchase Orders
    - link "Agent Memory":
      - /url: /memory
      - img
      - text: Agent Memory
    - link "Agent Activity":
      - /url: /agents
      - img
      - text: Agent Activity
    - link "Data Sources":
      - /url: /data-sources
      - img
      - text: Data Sources
    - link "Settings":
      - /url: /settings
      - img
      - text: Settings
  - text: Playwright QA PW Retail si2riy BUSINESS_ADMIN Demo Data Active
  - button "Sign out":
    - img
    - text: Sign out
- banner:
  - text: PW Retail si2riy • Data → Insight → Prediction → Approval → Action → Memory Demo Retail Dataset Labelled
  - link "Ask AI Analyst":
    - /url: /analyst
    - img
    - text: Ask AI Analyst
- main:
  - heading "Purchase Orders & Approvals" [level=1]
  - paragraph: Human-in-the-loop authorization gate — AI drafts replenishment orders, authorized humans approve before dispatch
  - button "New Purchase Order":
    - img
    - text: New Purchase Order
  - button "All"
  - button "Draft"
  - button "Pending Approval"
  - button "Approved"
  - button "Sent"
  - button "Received"
  - button "Rejected"
- img
- paragraph: Route Optimized & Saved
- paragraph: Reduced distance by 106.28 km (37%).
- button:
  - img
- alert
```

# Test source

```ts
  1  | import { test, expect } from "@playwright/test";
  2  | 
  3  | test("full DecisionOS light-theme browser E2E workflow", async ({ page }) => {
  4  |   const consoleErrors: string[] = [];
  5  |   const pageErrors: string[] = [];
  6  |   const server5xx: string[] = [];
  7  | 
  8  |   page.on("console", (msg) => {
  9  |     if (msg.type() === "error") consoleErrors.push(msg.text());
  10 |   });
  11 |   page.on("pageerror", (err) => pageErrors.push(err.message));
  12 |   page.on("response", (res) => {
  13 |     if (res.status() >= 500) server5xx.push(`${res.status()} ${res.url()}`);
  14 |   });
  15 | 
  16 |   const unique = Math.random().toString(36).slice(2, 8);
  17 |   const email = `pw_e2e_${unique}@audit.example`;
  18 | 
  19 |   // 1. Register isolated org
  20 |   await page.goto("/register");
  21 |   await page.getByPlaceholder("Alex Morgan").fill("Playwright QA");
  22 |   await page.getByPlaceholder("Northwind Retail Group").fill(`PW Retail ${unique}`);
  23 |   await page.getByPlaceholder("alex@northwind.com").fill(email);
  24 |   await page.getByPlaceholder("••••••••").fill("StrongPass123!");
  25 |   await page.getByRole("button", { name: /Launch Workspace/i }).click();
  26 | 
  27 |   await page.waitForURL("**/dashboard", { timeout: 20_000 });
  28 | 
  29 |   // Verify light theme canvas background (#F8FAFC -> rgb(248, 250, 252))
  30 |   const bgColor = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  31 |   expect(bgColor).toBe("rgb(248, 250, 252)");
  32 | 
  33 |   // 2. Load Demo Dataset & wait for seeded badge + data before navigating
  34 |   await page.getByRole("button", { name: /Load Demo Retail Dataset/i }).click();
  35 |   await expect(page.getByText("Demo Data Active")).toBeVisible({ timeout: 30_000 });
  36 |   await expect(page.getByText(/Stockout Risk Watchlist/i)).toBeVisible({ timeout: 20_000 });
  37 |   await page.getByRole("button", { name: "Last 7 Days" }).click();
  38 |   await page.getByRole("button", { name: "Last 30 Days" }).click();
  39 | 
  40 |   // 3. AI Analyst -> Verified SQL Analysis + View Table toggle + Live NL Question
  41 |   await page.getByRole("link", { name: "AI Analyst", exact: true }).click();
  42 |   await page.waitForURL("**/analyst");
  43 |   await page.getByText("Top 5 Selling Products by Revenue").click();
  44 |   await expect(page.getByRole("button", { name: /View Table/i })).toBeVisible({ timeout: 15_000 });
  45 |   await page.getByRole("button", { name: /View Table/i }).click();
  46 | 
  47 |   // Also run a real natural-language Gemini query in the browser
  48 |   await page.getByPlaceholder(/Ask a question about sales/i).fill("Show sales performance by warehouse");
  49 |   await page.getByRole("button", { name: /^Ask$/ }).click();
  50 |   await expect(page.getByText(/San Francisco Hub/i).first()).toBeVisible({ timeout: 30_000 });
  51 | 
  52 |   // 4. Inventory Intelligence -> Catalog + Stockout Predictions
  53 |   await page.getByRole("link", { name: "Inventory Intelligence" }).click();
  54 |   await page.waitForURL("**/inventory");
  55 |   await expect(page.getByText("ProNoise ANC Headphones")).toBeVisible({ timeout: 15_000 });
  56 |   await page.getByRole("button", { name: /Stockout Predictions & ML Forecast/i }).click();
  57 |   await expect(page.getByText(/Model Limitation:/i).first()).toBeVisible({ timeout: 10_000 });
  58 | 
  59 |   // 5. Logistics -> Select Top 5 + Optimize Route
  60 |   await page.getByRole("link", { name: "Logistics" }).click();
  61 |   await page.waitForURL("**/logistics");
  62 |   await page.getByRole("button", { name: "Select Top 5" }).click();
  63 |   await page.getByRole("button", { name: /Generate & Save Optimized Route/i }).click();
  64 |   await expect(page.getByText(/Original vs Optimized Route Comparison/i)).toBeVisible({ timeout: 20_000 });
  65 | 
  66 |   // 6. Purchase Orders -> Approve pending demo PO
  67 |   await page.getByRole("link", { name: "Purchase Orders" }).click();
  68 |   await page.waitForURL("**/orders");
> 69 |   await expect(page.getByText("PO-DEMO-5001")).toBeVisible({ timeout: 15_000 });
     |                                                ^ Error: expect(locator).toBeVisible() failed
  70 |   await page.getByRole("button", { name: "Approve" }).first().click();
  71 |   await page.getByRole("button", { name: /Confirm approve/i }).click();
  72 |   await expect(page.getByText("Approved").first()).toBeVisible({ timeout: 15_000 });
  73 | 
  74 |   // 7. Agent Memory Center -> Run 01 vs Run 02 Demo
  75 |   await page.getByRole("link", { name: "Agent Memory" }).click();
  76 |   await page.waitForURL("**/memory");
  77 |   await page.getByRole("button", { name: /Execute Run 01/i }).click();
  78 |   await expect(page.getByText(/RUN 01 — Baseline/i)).toBeVisible({ timeout: 20_000 });
  79 |   await expect(page.getByText(/RUN 02 — Memory-Guided/i)).toBeVisible({ timeout: 20_000 });
  80 |   await expect(page.getByText(/What Changed & Why/i)).toBeVisible({ timeout: 10_000 });
  81 | 
  82 |   // 8. Visit Agents, Data Sources, Settings, Team, Integrations + Mobile viewport
  83 |   for (const path of ["/agents", "/data-sources", "/settings", "/settings/team", "/settings/integrations"]) {
  84 |     await page.goto(path, { waitUntil: "networkidle" });
  85 |   }
  86 | 
  87 |   await page.setViewportSize({ width: 390, height: 844 });
  88 |   await page.goto("/dashboard", { waitUntil: "networkidle" });
  89 |   const overflowX = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2);
  90 |   expect(overflowX).toBe(false);
  91 | 
  92 |   expect(pageErrors).toEqual([]);
  93 |   expect(server5xx).toEqual([]);
  94 |   expect(consoleErrors).toEqual([]);
  95 | });
  96 | 
```