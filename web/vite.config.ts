import { readdirSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { defineConfig, type Plugin } from "vite";

const FIXTURES = fileURLToPath(new URL("./fixtures", import.meta.url));
const SCENE_NAME = /^[A-Za-z0-9_-]+\.json$/;

// The scenes the viewer's picker offers: every scene file in fixtures/, served as scenes.json.
function listScenes(): string[] {
  return readdirSync(FIXTURES).filter((f) => SCENE_NAME.test(f)).sort();
}

function scenePicker(): Plugin {
  return {
    name: "scene-picker",
    configureServer(server) {
      server.middlewares.use("/scenes.json", (_req, res) => {
        res.setHeader("Content-Type", "application/json");
        res.end(JSON.stringify(listScenes()));
      });
    },
    generateBundle() {
      this.emitFile({ type: "asset", fileName: "scenes.json", source: JSON.stringify(listScenes()) });
    },
  };
}

// Serve the fixture scene as the public scene.json, so the viewer loads it at ./scene.json.
// base "./" keeps asset paths relative, so the same build works at / locally and at /<repo>/ on GitHub Pages.
export default defineConfig({
  base: "./",
  publicDir: "fixtures",
  build: { outDir: "dist" },
  plugins: [scenePicker()],
});
