import { Router } from "express";

import { loginUser } from "../services/advaServer.js";
import { handleServiceRequest } from "./api.js";

const router = Router();

router.post(
  "/",
  handleServiceRequest((request) => loginUser(request.body)),
);

export default router;
