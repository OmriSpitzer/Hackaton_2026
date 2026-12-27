import { CONFIG } from "../../config.js";

const advaServerUrl = CONFIG.adva_server_url;

function buildAdvaServerUrl(path) {
  return `${advaServerUrl.replace(/\/$/, "")}${path}`;
}

async function readAdvaServerBody(response) {
  const text = await response.text();
  if (!text) {
    return null;
  }
  try {
    return JSON.parse(text);
  } catch {
    return { detail: text };
  }
}

export async function requestAdvaServer(path, options = {}) {
  const response = await fetch(buildAdvaServerUrl(path), {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  const body = await readAdvaServerBody(response);
  if (!response.ok) {
    const error = new Error(body?.detail || `adva_server request failed: ${response.status}`);
    error.status = response.status;
    error.body = body;
    throw error;
  }
  return { status: response.status, body };
}

export async function getAdvaServerHealth() {
  return requestAdvaServer("/");
}

export async function createUser(user) {
  return requestAdvaServer("/users/", {
    method: "POST",
    body: JSON.stringify(user),
  });
}

export async function loginUser(credentials) {
  return requestAdvaServer("/users/login", {
    method: "POST",
    body: JSON.stringify(credentials),
  });
}

export async function listUsers() {
  return requestAdvaServer("/users/");
}

export async function getUser(userId) {
  return requestAdvaServer(`/users/${userId}`);
}

export async function updateUser(userId, user) {
  return requestAdvaServer(`/users/${userId}`, {
    method: "PUT",
    body: JSON.stringify(user),
  });
}

export async function deleteUser(userId) {
  return requestAdvaServer(`/users/${userId}`, {
    method: "DELETE",
  });
}

export async function createNotification(notification) {
  return requestAdvaServer("/notifications", {
    method: "POST",
    body: JSON.stringify(notification),
  });
}

export async function listNotifications() {
  return requestAdvaServer("/notifications");
}

export async function getNotification(notificationId) {
  return requestAdvaServer(`/notifications/${notificationId}`);
}

export async function updateNotification(notificationId, notification) {
  return requestAdvaServer(`/notifications/${notificationId}`, {
    method: "PUT",
    body: JSON.stringify(notification),
  });
}

export async function deleteNotification(notificationId) {
  return requestAdvaServer(`/notifications/${notificationId}`, {
    method: "DELETE",
  });
}
