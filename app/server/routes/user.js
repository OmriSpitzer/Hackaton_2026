import { Router } from "express";

import {
  createUser,
  deleteUser,
  getUser,
  listUsers,
  updateUser,
} from "../services/advaServer.js";
import { handleServiceRequest } from "./api.js";

const router = Router();

router.post(
  "/",
  handleServiceRequest((request) => createUser(request.body)),
);

router.get("/", handleServiceRequest(() => listUsers()));

router.get(
  "/:userId",
  handleServiceRequest((request) => getUser(request.params.userId)),
);

router.put(
  "/:userId",
  handleServiceRequest((request) => updateUser(request.params.userId, request.body)),
);

router.delete(
  "/:userId",
  handleServiceRequest((request) => deleteUser(request.params.userId)),
);

export default router;
