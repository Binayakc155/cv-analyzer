import { ApiError, messageForStatus } from "@/lib/api/errors";
import { clientConfig } from "@/lib/config/env";

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 120_000);
  const csrf = typeof document === "undefined" ? undefined : document.cookie.split("; ").find((part) => part.startsWith("cv_csrf_token="))?.split("=")[1];
  const method = (init.method || "GET").toUpperCase();
  try {
    const target = path === "/health" || path === "/health/database" ? `${clientConfig.apiBaseUrl}${path}` : `/api/backend${path}`;
    const response = await fetch(target, {
      ...init,
      headers: { Accept: "application/json", ...(method !== "GET" && csrf ? { "x-csrf-token": decodeURIComponent(csrf) } : {}), ...init.headers },
      credentials: "include",
      signal: controller.signal,
      cache: "no-store",
    });
    if (!response.ok) {
      let message = messageForStatus(response.status);
      try { const body = await response.json(); if (typeof body?.detail === "string") message = body.detail; } catch { /* non-JSON error */ }
      throw new ApiError(response.status, message);
    }
    if (response.status === 204) return undefined as T;
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError(408, "The backend request timed out.");
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

export async function apiDownload(path: string): Promise<Blob> {
  const response = await fetch(`/api/backend${path}`, { credentials: "include", cache: "no-store" });
  if (!response.ok) throw new ApiError(response.status, messageForStatus(response.status));
  return response.blob();
}
