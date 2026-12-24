import { test, expect, type Page } from "@playwright/test";
import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

type Viewer = { pointColours: () => Record<string, string> };

const VOCAB = ("the of and to in a is that it for was on as with his they at be this from or had by not but " +
  "what some we can out other were all there when up use your how said an each she which do their time if " +
  "will way about many then them write would like so these her long make thing see him two has look more").split(" ");

// Deterministic English-like prose, so the same run always gives the same scene.
function prose(seed: number, count: number): string {
  let s = seed;
  const out: string[] = [];
  for (let i = 0; i < count; i++) {
    s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff;
    let w = VOCAB[s % VOCAB.length];
    if (i % 17 === 16) w += ".";
    out.push(w);
    if (i % 53 === 52) out.push("\n\n");
  }
  return out.join(" ");
}

// Writes files under a fresh folder and returns its path. Keys are relative paths.
function folder(files: Record<string, string | Buffer>): string {
  const root = mkdtempSync(join(tmpdir(), "stylo-upload-"));
  for (const [rel, body] of Object.entries(files)) {
    const full = join(root, rel);
    mkdirSync(join(full, ".."), { recursive: true });
    writeFileSync(full, body);
  }
  return root;
}

const goodSet = (): Record<string, string> => ({
  "alpha/a1.txt": prose(1, 300),
  "alpha/a2.txt": prose(2, 320),
  "beta/b1.txt": prose(3, 280),
  "beta/b2.txt": prose(4, 310),
});

async function openDialog(page: Page): Promise<void> {
  await page.goto("/");
  await page.waitForSelector("body[data-ready='true']");
  await page.getByTestId("upload-open").click();
  await expect(page.getByTestId("upload-dialog")).toBeVisible();
}

test("A. the how-to pop-up explains the folder and the format", async ({ page }) => {
  await openDialog(page);
  const dialog = page.getByTestId("upload-dialog");
  await expect(dialog).toContainText("How to use it");
  await expect(dialog).toContainText("UTF-8");
  await expect(dialog).toContainText("at least 100 words");
  await expect(dialog).toContainText("Nothing is uploaded");
});

test("B. a valid folder replaces the scene and labels come from subfolders", async ({ page }) => {
  await openDialog(page);
  await page.getByTestId("folder-input").setInputFiles(folder(goodSet()));
  await expect(page.getByTestId("upload-dialog")).toBeHidden();
  await expect(page.getByTestId("source")).toContainText("your texts (4 files)");
  const ids = Object.keys(await page.evaluate(() => (window.__viewer as Viewer).pointColours()));
  expect(ids.sort()).toEqual(["alpha/a1", "alpha/a2", "beta/b1", "beta/b2"]);
  await expect(page.getByTestId("legend-alpha")).toBeVisible();
  await expect(page.getByTestId("legend-beta")).toBeVisible();
  await expect(page.getByTestId("pc-3")).toBeVisible();
});

test("C. a binary file is refused by name and the scene stays as it was", async ({ page }) => {
  await openDialog(page);
  const files = { ...goodSet(), "alpha/bad.txt": Buffer.from([0x68, 0x69, 0x00, 0x01, 0x02, 0x03]), "beta/data.csv": "a,b\n1,2\n" };
  await page.getByTestId("folder-input").setInputFiles(folder(files));
  const errors = page.getByTestId("upload-errors");
  await expect(errors).toContainText("bad.txt: contains binary data");
  await expect(errors).toContainText("data.csv: not a .txt file");
  await expect(page.getByTestId("upload-dialog")).toBeVisible();
  await expect(page.getByTestId("upload-status")).toContainText("Upload refused");
  const ids = Object.keys(await page.evaluate(() => (window.__viewer as Viewer).pointColours()));
  expect(ids).toHaveLength(7); // still the test scene
});

test("D. short, non-UTF-8, empty and table-like files are each refused", async ({ page }) => {
  await openDialog(page);
  const files = {
    ...goodSet(),
    "beta/short.txt": prose(9, 20),
    "beta/latin1.txt": Buffer.from([0x63, 0x61, 0x66, 0xe9, 0x20, 0x6e, 0x6f, 0x6e, 0x20, 0x20, 0x20, 0x20]),
    "beta/empty.txt": "",
    "alpha/table.txt": Array.from({ length: 200 }, (_, i) => `${i},${i * 3},${i * 7},${i % 9}`).join("\n"),
  };
  await page.getByTestId("folder-input").setInputFiles(folder(files));
  const errors = page.getByTestId("upload-errors");
  await expect(errors).toContainText("short.txt: 20 words");
  await expect(errors).toContainText("latin1.txt: not UTF-8");
  await expect(errors).toContainText("empty.txt: the file is empty");
  await expect(errors).toContainText("table.txt: mostly not letters");
});

test("E. fewer than four texts is refused", async ({ page }) => {
  await openDialog(page);
  const three = { "a.txt": prose(1, 300), "b.txt": prose(2, 300), "c.txt": prose(3, 300) };
  await page.getByTestId("folder-input").setInputFiles(folder(three));
  await expect(page.getByTestId("upload-errors")).toContainText("3 text file(s) found; at least 4 are needed");
});

test("F. labels from folder names are shown as text, not markup", async ({ page }) => {
  await openDialog(page);
  const files = {
    "<img src=x>/x1.txt": prose(5, 300),
    "<img src=x>/x2.txt": prose(6, 300),
    "plain/y1.txt": prose(7, 300),
    "plain/y2.txt": prose(8, 300),
  };
  await page.getByTestId("folder-input").setInputFiles(folder(files));
  await expect(page.getByTestId("upload-dialog")).toBeHidden();
  await expect(page.getByTestId("legend")).toContainText("<img src=x>");
  await expect(page.locator("#legend img")).toHaveCount(0);
});

test("G. the test scene can be restored after an upload", async ({ page }) => {
  await openDialog(page);
  await page.getByTestId("folder-input").setInputFiles(folder(goodSet()));
  await expect(page.getByTestId("source")).toContainText("your texts");
  await page.getByTestId("reset-scene").click();
  await expect(page.getByTestId("source")).toContainText("scene.json");
  await expect.poll(async () => Object.keys(await page.evaluate(() => (window.__viewer as Viewer).pointColours())).length).toBe(7);
});
