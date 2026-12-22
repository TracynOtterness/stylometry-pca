import { test, expect } from "@playwright/test";

type Viewer = {
  cameraDistance: () => number;
  pointColours: () => Record<string, string>;
  pcDistance: () => number;
};

async function open(page: import("@playwright/test").Page) {
  await page.goto("/");
  await page.waitForSelector("body[data-ready='true']");
}

test("1. loads and draws one point per document", async ({ page }) => {
  await open(page);
  await expect(page.getByTestId("stage").locator("canvas")).toBeVisible();
  const ids = Object.keys(await page.evaluate(() => (window.__viewer as Viewer).pointColours()));
  expect(ids).toHaveLength(7);
  expect(ids).toContain("a-01");
});

test("2a. left-drag rotates the cloud", async ({ page }) => {
  await open(page);
  const canvas = page.getByTestId("stage").locator("canvas");
  const box = (await canvas.boundingBox())!;
  const before = await canvas.screenshot();
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 200, box.y + box.height / 2, { steps: 10 });
  await page.mouse.up();
  await page.waitForTimeout(300);
  expect(Buffer.compare(before, await canvas.screenshot())).not.toBe(0);
});

test("2b. wheel zooms in and double-click resets the view", async ({ page }) => {
  await open(page);
  const canvas = page.getByTestId("stage").locator("canvas");
  const box = (await canvas.boundingBox())!;
  const start = await page.evaluate(() => (window.__viewer as Viewer).cameraDistance());
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.wheel(0, -600);
  await page.waitForTimeout(300);
  const zoomed = await page.evaluate(() => (window.__viewer as Viewer).cameraDistance());
  expect(zoomed).toBeLessThan(start);
  await page.mouse.dblclick(box.x + box.width / 2, box.y + box.height / 2);
  await page.waitForTimeout(300);
  const reset = await page.evaluate(() => (window.__viewer as Viewer).cameraDistance());
  expect(reset).toBeCloseTo(start, 1);
});

test("3. clicking a point shows its label and coordinates", async ({ page }) => {
  await open(page);
  const hit = await page.evaluate(() => (window.__viewer as Viewer & { projectPoint: (id: string) => { x: number; y: number } | null }).projectPoint("b-02"));
  expect(hit).not.toBeNull();
  const canvas = page.getByTestId("stage").locator("canvas");
  const box = (await canvas.boundingBox())!;
  await page.mouse.click(box.x + hit!.x, box.y + hit!.y);
  await expect(page.getByTestId("inspect-id")).toHaveText("b-02");
  await expect(page.getByTestId("inspect-label")).toHaveText("beta");
  await expect(page.getByTestId("inspect-pc")).toContainText("PC1 1.60");
});

test("4. breakdown pane lists loadings by size with signs, and updates per PC", async ({ page }) => {
  await open(page);
  const rows = page.getByTestId("breakdown").getByTestId("loading");
  await expect(rows.first()).toContainText("fw:the");
  await expect(rows.first()).toContainText("+0.42");
  await expect(page.getByTestId("breakdown")).toContainText("explains 46%");
  await page.getByTestId("pc-2").click();
  await expect(page.getByTestId("breakdown")).toContainText("PC2");
  await expect(rows.first()).toContainText("punct:,");
  await expect(page.getByTestId("pc-2")).toHaveAttribute("aria-pressed", "true");
});

test("5. colour by label recolours points and matches the legend", async ({ page }) => {
  await open(page);
  const colours = await page.evaluate(() => (window.__viewer as Viewer).pointColours());
  expect(colours["a-01"]).toBe("#e4572e");
  expect(colours["b-01"]).toBe("#17bebb");
  expect(colours["u-01"]).toBe("#8b949e");
  await expect(page.getByTestId("legend-alpha")).toBeVisible();
  await page.getByTestId("color-field").selectOption("none");
  const after = await page.evaluate(() => (window.__viewer as Viewer).pointColours());
  expect(new Set(Object.values(after))).toEqual(new Set(["#8b949e"]));
  await expect(page.getByTestId("legend")).toBeEmpty();
});

test("6. visual check: screenshot is saved for review", async ({ page }) => {
  await open(page);
  await page.screenshot({ path: "test-results/viewer.png", fullPage: true });
});
