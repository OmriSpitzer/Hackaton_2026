import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

import { CONFIG } from "./config.js";

export default defineConfig({
  plugins: [react()],
  server: {
    port: CONFIG.port,
  },
  build: {
    outDir: "dist",
  },
});
