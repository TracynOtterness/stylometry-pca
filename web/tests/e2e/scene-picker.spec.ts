import { test, expect } from "@playwright/test";

type Viewer = {
  pointColours: () => Record<string, string>;
};

async function open(page: import("@playwright/test").Page) {
  await page.goto("/");
  await page.waitForSelector("body[data-ready='true']");
}

test("7. scene picker lists the fixture scenes and switches between them", async ({ page }) => {
  await open(page);
  const picker = page.getByTestId("scene-field");
  await expect(picker.locator("option")).toHaveText(["federalist-scene.json", "scene.json"]);
  await expect(picker).toHaveValue("scene.json");
  await expect(page.getByTestId("stage").locator("canvas")).toBeVisible();

  await picker.selectOption("federalist-scene.json");
  await expect(page).toHaveURL(/[?&]scene=federalist-scene\.json/);
  await expect
    .poll(async () => Object.keys(await page.evaluate(() => (window.__viewer as Viewer).pointColours())).length)
    .toBe(85);
  await expect(page.getByTestId("pc-buttons").locator("button")).toHaveCount(10);

  await picker.selectOption("scene.json");
  await expect
    .poll(async () => Object.keys(await page.evaluate(() => (window.__viewer as Viewer).pointColours())).length)
    .toBe(7);
});
