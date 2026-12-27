import { Router } from "express";

import { CONFIG } from "../../config.js";
import { getAdvaServerHealth } from "../services/advaServer.js";
import { handleRouteRequest } from "./api.js";

const router = Router();

router.get("/", (_request, response) => {
  response.json({ status: "ok", service: CONFIG.app_name, version: CONFIG.app_version });
});

router.get(
  "/ready",
  handleRouteRequest(async (_request, response) => {
    await getAdvaServerHealth();
    response.json({ status: "ok", service: CONFIG.app_name, version: CONFIG.app_version });
  }),
);

export default router;
