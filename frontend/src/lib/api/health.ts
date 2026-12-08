import { apiRequest } from "@/lib/api/client";

export type HealthResponse = Record<string, string>;

export function getHealth() {
  return apiRequest<HealthResponse>("/health");
}

export function getDatabaseHealth() {
  return apiRequest<HealthResponse>("/health/database");
}
