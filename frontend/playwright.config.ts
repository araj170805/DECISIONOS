import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  timeout: 60_000,
  use: {
    baseURL: process.env.NEXT_PUBLIC_APP_URL || "http://localhost:3000",
    headless: true,
    channel: process.env.CI ? undefined : "msedge",
    viewport: { width: 1440, height: 900 },
  },
});
