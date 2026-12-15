import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, bearer, jsonBody, safeDetail } from "@/lib/server/backend";
import { clearSessionCookies, setSessionCookies } from "@/lib/server/cookies";
import { csrfValid } from "@/lib/server/csrf";
import { isSupabaseAuthMode, supabaseRefreshSession } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

const UUID = "[0-9a-fA-F-]{36}";
const ALLOWED: Array<{ method: string; pattern: RegExp }> = [
  { method: "GET", pattern: /^\/api\/v1\/dashboard\/candidate$/ },
  { method: "GET", pattern: /^\/api\/v1\/dashboard\/employer(?:\?.*)?$/ },
  { method: "GET", pattern: /^\/api\/v1\/dashboard\/admin$/ },
  { method: "GET", pattern: /^\/api\/v1\/admin\/system-health$/ },
  { method: "GET", pattern: /^\/api\/v1\/admin\/models$/ },
  { method: "GET", pattern: /^\/api\/v1\/admin\/audit-logs(?:\?.*)?$/ },
  { method: "GET", pattern: /^\/api\/v1\/admin\/users(?:\?.*)?$/ },
  { method: "PATCH", pattern: new RegExp(`^\\/api\\/v1\\/admin\\/users\\/${UUID}\\/status$`) },
  { method: "GET", pattern: /^\/api\/v1\/resumes(?:\?.*)?$/ },
  { method: "POST", pattern: /^\/api\/v1\/resumes\/upload$/ },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/resumes\\/${UUID}(?:\\/(?:download|extraction|skills))?$`) },
  { method: "POST", pattern: new RegExp(`^\\/api\\/v1\\/resumes\\/${UUID}\\/(?:extract|skills\\/extract)$`) },
  { method: "DELETE", pattern: new RegExp(`^\\/api\\/v1\\/resumes\\/${UUID}$`) },
  { method: "GET", pattern: /^\/api\/v1\/jobs(?:\?.*)?$/ },
  { method: "POST", pattern: /^\/api\/v1\/jobs$/ },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/jobs\\/${UUID}$`) },
  { method: "PATCH", pattern: new RegExp(`^\\/api\\/v1\\/jobs\\/${UUID}$`) },
  { method: "DELETE", pattern: new RegExp(`^\\/api\\/v1\\/jobs\\/${UUID}$`) },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/jobs\\/${UUID}\\/skills$`) },
  { method: "POST", pattern: new RegExp(`^\\/api\\/v1\\/jobs\\/${UUID}\\/skills\\/extract$`) },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/jobs\\/${UUID}\\/applications(?:\\?.*)?$`) },
  { method: "POST", pattern: new RegExp(`^\\/api\\/v1\\/jobs\\/${UUID}\\/rankings$`) },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/jobs\\/${UUID}\\/rankings$`) },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/rankings\\/${UUID}$`) },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/rankings\\/${UUID}\\/results(?:\\?.*)?$`) },
  { method: "GET", pattern: /^\/api\/v1\/matching(?:\?.*)?$/ },
  { method: "POST", pattern: /^\/api\/v1\/matching\/analyze$/ },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/matching\\/${UUID}(?:\\/score)?$`) },
  { method: "POST", pattern: new RegExp(`^\\/api\\/v1\\/matching\\/${UUID}\\/score$`) },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/resumes\\/${UUID}\\/recommendations(?:\\?.*)?$`) },
  { method: "POST", pattern: new RegExp(`^\\/api\\/v1\\/resumes\\/${UUID}\\/recommendations\\/generate$`) },
  { method: "GET", pattern: /^\/api\/v1\/applications(?:\?.*)?$/ },
  { method: "POST", pattern: /^\/api\/v1\/applications$/ },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/applications\\/${UUID}$`) },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/applications\\/${UUID}\\/resume(?:\\/(?:download|extraction))?$`) },
  { method: "POST", pattern: new RegExp(`^\\/api\\/v1\\/applications\\/${UUID}\\/withdraw$`) },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/resumes\\/${UUID}\\/anomalies(?:\\?.*)?$`) },
  { method: "POST", pattern: new RegExp(`^\\/api\\/v1\\/resumes\\/${UUID}\\/anomalies\\/analyze$`) },
  { method: "GET", pattern: /^\/api\/v1\/skill-gaps(?:\?.*)?$/ },
  { method: "POST", pattern: /^\/api\/v1\/experimental\/core-ai\/screening\/preview$/ },
  { method: "POST", pattern: /^\/api\/v1\/experimental\/core-ai\/integrity\/preview$/ },
  { method: "POST", pattern: new RegExp("^\\/api\\/v1\\/experimental\\/core-ai\\/ranking\\/" + UUID + "$") },
  { method: "POST", pattern: /^\/api\/v1\/skill-gaps\/analyze$/ },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/skill-gaps\\/${UUID}$`) },
  { method: "PATCH", pattern: new RegExp(`^\\/api\\/v1\\/skill-gaps\\/${UUID}\\/confirmations$`) },
  { method: "POST", pattern: new RegExp(`^\\/api\\/v1\\/skill-gaps\\/${UUID}\\/roadmap$`) },
  { method: "GET", pattern: /^\/api\/v1\/learning-roadmaps(?:\?.*)?$/ },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/learning-roadmaps\\/${UUID}$`) },
  { method: "PATCH", pattern: new RegExp(`^\\/api\\/v1\\/learning-roadmaps\\/${UUID}\\/items\\/[^/]+$`) },
  { method: "GET", pattern: /^\/api\/v1\/reports$/ },
  { method: "POST", pattern: /^\/api\/v1\/reports\/generate$/ },
  { method: "GET", pattern: new RegExp(`^\\/api\\/v1\\/reports\\/${UUID}(?:\\/download)?$`) },
  { method: "DELETE", pattern: new RegExp(`^\\/api\\/v1\\/reports\\/${UUID}$`) },
];

function backendPath(path: string[], search: string) {
  return `/${path.join("/")}${search}`;
}

function allowed(method: string, path: string) {
  return ALLOWED.some((item) => item.method === method && item.pattern.test(path));
}

const PROVENANCE_KEYS = /^(model_provenance|artifact_provenance|model_versions|provenance)$/i;
const SENSITIVE_METADATA_KEYS = /(path|directory|checkpoint|artifact|pipeline|config|encoder|calibrator|retrieval|token|secret|storage|uri|root|file)/i;
const SAFE_METADATA_KEYS = /^(device|runtime|status|architecture|model|model_version|version|weights|skill|semantic|original|contextual|qualified|prototype_only|review_required|timing|inference_seconds|extraction_seconds|total_seconds|rss_before_mb|rss_after_mb|rss_delta_mb|catalog_version|engine)$/i;

function looksLikePrivatePath(value: string) {
  return /(^|[\\/])models([\\/])|^[A-Za-z]:[\\/]|\.((py)|(joblib)|(pt)|(bin)|(json)|(safetensors))$/i.test(value);
}

function sanitizeProvenance(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(sanitizeProvenance).filter((item) => item !== undefined);
  if (value && typeof value === "object") {
    const output: Record<string, unknown> = {};
    for (const [key, item] of Object.entries(value)) {
      if (SENSITIVE_METADATA_KEYS.test(key) || !SAFE_METADATA_KEYS.test(key)) continue;
      if (typeof item === "string" && looksLikePrivatePath(item)) continue;
      const sanitized = sanitizeProvenance(item);
      if (sanitized !== undefined) output[key] = sanitized;
    }
    return output;
  }
  if (typeof value === "string" && looksLikePrivatePath(value)) return undefined;
  return value;
}

function sanitizeBackendJson(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(sanitizeBackendJson);
  if (value && typeof value === "object") {
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, PROVENANCE_KEYS.test(key) ? sanitizeProvenance(item) : sanitizeBackendJson(item)]));
  }
  return value;
}

async function handler(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  const { path } = await context.params;
  const target = backendPath(path, request.nextUrl.search);
  if (!allowed(request.method, target)) return NextResponse.json({ detail: "This API route is not available through the frontend." }, { status: 404 });

  const { access, refresh, csrf } = await authCookies();
  if (!access && !(request.method === "GET" && refresh)) return NextResponse.json({ detail: "Authentication required" }, { status: 401 });
  if (request.method !== "GET" && !csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });

  const headers: Record<string, string> = { Accept: request.headers.get("accept") || "application/json", ...bearer(access) };
  const contentType = request.headers.get("content-type");
  if (contentType) headers["Content-Type"] = contentType;
  const body = request.method === "GET" || request.method === "HEAD" ? undefined : await request.arrayBuffer();
  let response = await backendRequest(target, { method: request.method, headers, body });
  let rotated: { access_token?: string; refresh_token?: string } | null = null;
  if (response.status === 401 && refresh && request.method === "GET") {
    try {
      const refreshBody = isSupabaseAuthMode()
        ? await supabaseRefreshSession(refresh)
        : await (async () => {
          const refreshResponse = await backendRequest("/api/v1/auth/refresh", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: refresh }) });
          const body = await jsonBody(refreshResponse) as { access_token?: string; refresh_token?: string } | null;
          if (!refreshResponse.ok || !body?.access_token || !body.refresh_token) throw new Error("refresh_failed");
          return body;
        })();
      rotated = refreshBody;
      response = await backendRequest(target, { method: request.method, headers: { ...headers, ...bearer(refreshBody.access_token) }, body });
    } catch {
      const expired = NextResponse.json({ detail: "Session expired" }, { status: 401 });
      clearSessionCookies(expired, request.nextUrl.protocol === "https:");
      return expired;
    }
  }

  const responseType = response.headers.get("content-type");
  const responseBody = response.status === 204 ? null : await response.arrayBuffer();
  let outputBody: BodyInit | null = responseBody;
  if (responseBody && responseType?.toLowerCase().includes("application/json")) {
    try {
      const parsed = JSON.parse(new TextDecoder().decode(responseBody));
      outputBody = JSON.stringify(sanitizeBackendJson(parsed));
    } catch {
      outputBody = responseBody;
    }
  }
  const output = new NextResponse(outputBody, { status: response.status });
  if (responseType) output.headers.set("content-type", responseType);
  const disposition = response.headers.get("content-disposition");
  if (disposition) output.headers.set("content-disposition", disposition);
  if (rotated) setSessionCookies(output, rotated.access_token!, rotated.refresh_token!, request.nextUrl.protocol === "https:");
  return output;
}

export const GET = handler;
export const POST = handler;
export const PATCH = handler;
export const DELETE = handler;
