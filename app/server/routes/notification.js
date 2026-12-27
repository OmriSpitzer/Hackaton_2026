import { Router } from "express";

import {
  createNotification,
  deleteNotification,
  getNotification,
  listNotifications,
  updateNotification,
} from "../services/advaServer.js";
import { handleServiceRequest } from "./api.js";

const router = Router();

router.post(
  "/",
  handleServiceRequest((request) => createNotification(request.body)),
);

router.get("/", handleServiceRequest(() => listNotifications()));

router.get(
  "/:notificationId",
  handleServiceRequest((request) => getNotification(request.params.notificationId)),
);

router.put(
  "/:notificationId",
  handleServiceRequest((request) =>
    updateNotification(request.params.notificationId, request.body),
  ),
);

router.delete(
  "/:notificationId",
  handleServiceRequest((request) => deleteNotification(request.params.notificationId)),
);

export default router;
