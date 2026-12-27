import path from "node:path";

import express from "express";

import { CONFIG } from "../config.js";
import { createCorsMiddleware } from "./middleware/cors.js";
import { errorHandler, notFoundHandler } from "./middleware/errors.js";
import healthRouter from "./routes/health.js";
import loginRouter from "./routes/login.js";
import notificationRouter from "./routes/notification.js";
import userRouter from "./routes/user.js";

async function attachClient(app) {
  if (CONFIG.is_production) {
    app.use(express.static(CONFIG.dist_dir));
    app.get("*", (_request, response) => {
      response.sendFile(path.join(CONFIG.dist_dir, "index.html"));
    });
    return;
  }

  const { createServer: createViteServer } = await import("vite");
  const vite = await createViteServer({
    root: CONFIG.app_root,
    server: { middlewareMode: true },
    appType: "spa",
  });
  app.use(vite.middlewares);
}

async function startServer() {
  const app = express();

  app.use(createCorsMiddleware());
  app.use(express.json());

  app.use("/health", healthRouter);
  app.use("/login", loginRouter);
  app.use("/notifications", notificationRouter);
  app.use("/users", userRouter);

  await attachClient(app);

  app.use(notFoundHandler);
  app.use(errorHandler);

  app.listen(CONFIG.port, () => {
    console.log(`app listening on http://localhost:${CONFIG.port}`);
  });
}

startServer();
