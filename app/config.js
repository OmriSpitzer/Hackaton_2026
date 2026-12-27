import path from "node:path";
import { fileURLToPath } from "node:url";

import dotenv from "dotenv";

const appRoot = path.dirname(fileURLToPath(import.meta.url));

dotenv.config({ path: path.join(appRoot, ".env") });

export const CONFIG = {
  app_name: process.env.APP_NAME || "app",
  app_version: process.env.APP_VERSION || "0.2",
  port: Number(process.env.PORT) || 3000,
  adva_server_url: process.env.ADVA_SERVER_URL || "http://localhost:8000",
  node_env: process.env.NODE_ENV || "development",
  is_production:
    process.argv.includes("--production") || process.env.NODE_ENV === "production",
  app_root: appRoot,
  dist_dir: path.join(appRoot, "dist"),
};
