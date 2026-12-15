import type { AuthUser, LoginInput, RegisterInput, RegistrationResult } from "@/lib/auth/types";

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
  if (init.method && init.method !== "GET" && !csrfToken()) await fetch("/api/auth/csrf", { credentials: "include", cache: "no-store" });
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
  register: (input: RegisterInput) => authRequest<RegistrationResult>("/api/auth/register", { method: "POST", body: JSON.stringify(input) }),
  verifyEmail: (token: string) => authRequest<{ message: string }>("/api/auth/verify-email", { method: "POST", body: JSON.stringify({ token }) }),
  resendVerification: (email: string) => authRequest<{ message: string }>("/api/auth/resend-verification", { method: "POST", body: JSON.stringify({ email }) }),
  forgotPassword: (email: string) => authRequest<{ message: string }>("/api/auth/forgot-password", { method: "POST", body: JSON.stringify({ email }) }),
  exchangeRecoverySession: (access_token: string, refresh_token: string) => authRequest<void>("/api/auth/recovery-session", { method: "POST", body: JSON.stringify({ access_token, refresh_token }) }),
  exchangeEmailSession: (access_token: string, refresh_token: string) => authRequest<void>("/api/auth/email-session", { method: "POST", body: JSON.stringify({ access_token, refresh_token }) }),
  resetPassword: (token: string, new_password: string) => authRequest<void>("/api/auth/reset-password", { method: "POST", body: JSON.stringify({ token, new_password }) }),
  me: () => authRequest<AuthUser>("/api/auth/me"),
  refresh: () => authRequest<AuthUser>("/api/auth/refresh", { method: "POST", body: "{}" }),
  logout: () => authRequest<void>("/api/auth/logout", { method: "POST", body: "{}" }),
  logoutAll: () => authRequest<void>("/api/auth/logout-all", { method: "POST", body: "{}" }),
  changePassword: (current_password: string, new_password: string) => authRequest<void>("/api/auth/change-password", { method: "POST", body: JSON.stringify({ current_password, new_password }) }),
  updateProfile: (body: { display_name?: string; location?: string; organization_name?: string }) => authRequest<AuthUser>("/api/auth/profile", { method: "PATCH", body: JSON.stringify(body) }),
};
