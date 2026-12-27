export async function requestApp(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(body?.detail || "request failed");
    error.status = response.status;
    error.body = body;
    throw error;
  }
  return body;
}

export async function loginUser(credentials) {
  return requestApp("/login", {
    method: "POST",
    body: JSON.stringify(credentials),
  });
}

export async function listNotifications() {
  return requestApp("/notifications");
}

export async function createNotification(notification) {
  return requestApp("/notifications", {
    method: "POST",
    body: JSON.stringify(notification),
  });
}
