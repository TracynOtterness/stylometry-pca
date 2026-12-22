import { defineConfig } from "vite";

// Serve the fixture scene as the public scene.json, so the viewer loads it at ./scene.json.
export default defineConfig({
  publicDir: "fixtures",
  build: { outDir: "dist" },
});
