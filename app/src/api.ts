export interface LoginCredentials {
  username: string;
  password: string;
}

export interface AdvaUser {
  id: string;
  username: string;
  auth_level: number;
  created_at: string;
}

export interface NotificationItem {
  id?: string;
  title?: string;
  area?: string;
  severity?: string;
  message?: string;
  submitted_by?: string;
  created_at?: string;
}

interface RequestError extends Error {
  status?: number;
  body?: unknown;
}

export async function requestApp<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const detail =
      body && typeof body === "object" && "detail" in body
        ? String((body as { detail?: unknown }).detail)
        : "request failed";
    const error = new Error(detail) as RequestError;
    error.status = response.status;
    error.body = body;
    throw error;
  }
  return body as T;
}

export async function loginUser(credentials: LoginCredentials): Promise<AdvaUser> {
  return requestApp<AdvaUser>("/login", {
    method: "POST",
    body: JSON.stringify(credentials),
  });
}

export async function listNotifications(): Promise<NotificationItem[] | { notifications?: NotificationItem[] }> {
  return requestApp("/notifications");
}

export async function createNotification(notification: NotificationItem): Promise<{ id?: string } | null> {
  return requestApp("/notifications", {
    method: "POST",
    body: JSON.stringify(notification),
  });
}
