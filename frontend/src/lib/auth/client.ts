import type { AuthUser, LoginInput, RegisterInput } from "@/lib/auth/types";

export class AuthClientError extends Error {
  constructor(public readonly status: number, message: string) {
    super(message);
    this.name = "AuthClientError";
  }
}

function csrfToken() {
  if (typeof document === "undefined") return "";
  return document.cookie.split("; ").find((item) => item.startsWith("cv_csrf_token="))?.split("=")[1] ?? "";
}

async function authRequest<T>(path: string, init: RequestInit = {}) {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (init.method && init.method !== "GET") headers.set("x-csrf-token", csrfToken());
  const response = await fetch(path, { ...init, headers, credentials: "include", cache: "no-store" });
  if (!response.ok) {
    let message = `Authentication request failed (${response.status}).`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) message = body.detail;
    } catch { /* keep the safe generic message */ }
    throw new AuthClientError(response.status, message);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export const authClient = {
  init: () => fetch("/api/auth/csrf", { credentials: "include", cache: "no-store" }),
  login: (input: LoginInput) => authRequest<AuthUser>("/api/auth/login", { method: "POST", body: JSON.stringify(input) }),
  register: (input: RegisterInput) => authRequest<AuthUser>("/api/auth/register", { method: "POST", body: JSON.stringify(input) }),
  me: () => authRequest<AuthUser>("/api/auth/me"),
  refresh: () => authRequest<AuthUser>("/api/auth/refresh", { method: "POST", body: "{}" }),
  logout: () => authRequest<void>("/api/auth/logout", { method: "POST", body: "{}" }),
  logoutAll: () => authRequest<void>("/api/auth/logout-all", { method: "POST", body: "{}" }),
  changePassword: (current_password: string, new_password: string) => authRequest<void>("/api/auth/change-password", { method: "POST", body: JSON.stringify({ current_password, new_password }) }),
  updateProfile: (body: { display_name?: string; location?: string; organization_name?: string }) => authRequest<AuthUser>("/api/auth/profile", { method: "PATCH", body: JSON.stringify(body) }),
};

