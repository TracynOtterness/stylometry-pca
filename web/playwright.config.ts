import { fileURLToPath } from "node:url";
import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests/e2e",
  use: {
    baseURL: "http://localhost:5173",
    viewport: { width: 1280, height: 800 },
    deviceScaleFactor: 2,
    launchOptions: { executablePath: process.env.CHROMIUM_PATH },
  },
  webServer: {
    command: "npx vite --port 5173 --strictPort",
    cwd: fileURLToPath(new URL(".", import.meta.url)),
    url: "http://localhost:5173",
    reuseExistingServer: !process.env.CI,
  },
});
