import { cookies } from "next/headers";
import { ACCESS_COOKIE, CSRF_COOKIE, REFRESH_COOKIE, REGISTRATION_PROOF_COOKIE } from "@/lib/auth/cookies";

export const backendBaseUrl = (process.env.BACKEND_API_BASE_URL || process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

export async function backendRequest(path: string, init: RequestInit = {}) {
  return fetch(`${backendBaseUrl}${path}`, { ...init, headers: { Accept: "application/json", ...init.headers }, cache: "no-store" });
}

export async function authCookies() {
  const store = await cookies();
  return { access: store.get(ACCESS_COOKIE)?.value, refresh: store.get(REFRESH_COOKIE)?.value, csrf: store.get(CSRF_COOKIE)?.value, registrationProof: store.get(REGISTRATION_PROOF_COOKIE)?.value };
}

export function bearer(access: string | undefined): Record<string, string> { return access ? { Authorization: `Bearer ${access}` } : {}; }

export function safeDetail(body: unknown, fallback: string) {
  if (typeof body === "object" && body !== null && "detail" in body && typeof body.detail === "string") return body.detail;
  return fallback;
}

export async function jsonBody(response: Response) {
  try { return await response.json(); } catch { return null; }
}
