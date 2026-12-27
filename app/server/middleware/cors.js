import cors from "cors";

export function createCorsMiddleware() {
  return cors({
    origin: true,
    credentials: true,
  });
}
