import { defineConfig } from "vite";

// Serve the fixture scene as the public scene.json, so the viewer loads it at ./scene.json.
// base "./" keeps asset paths relative, so the same build works at / locally and at /<repo>/ on GitHub Pages.
export default defineConfig({
  base: "./",
  publicDir: "fixtures",
  build: { outDir: "dist" },
});
