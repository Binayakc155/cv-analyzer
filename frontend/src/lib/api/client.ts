import { clientConfig } from "@/lib/config/env";
import { ApiError, messageForStatus } from "@/lib/api/errors";

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), clientConfig.requestTimeoutMs);
  try {
    const response = await fetch(`${clientConfig.apiBaseUrl}${path}`, {
      ...init,
      headers: { Accept: "application/json", ...init.headers },
      signal: controller.signal,
      cache: "no-store",
    });
    if (!response.ok) throw new ApiError(response.status, messageForStatus(response.status));
    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError(408, "The backend request timed out.");
    }
    throw error;
  } finally {
    window.clearTimeout(timeout);
  }
}
