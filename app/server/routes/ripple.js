import { Router } from "express";

import { getRippleGraphAndDrop } from "../services/advaServer.js";
import { handleServiceRequest } from "./api.js";

const router = Router();

router.get("/", handleServiceRequest(() => getRippleGraphAndDrop()));

export default router;
