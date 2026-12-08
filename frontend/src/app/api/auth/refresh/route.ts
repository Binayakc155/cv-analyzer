import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, bearer, jsonBody, safeDetail } from "@/lib/server/backend";
import { clearSessionCookies, setSessionCookies } from "@/lib/server/cookies";
import { csrfValid } from "@/lib/server/csrf";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const { refresh, csrf } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  if (!refresh) return NextResponse.json({ detail: "Session expired" }, { status: 401 });
  const rotated = await backendRequest("/api/v1/auth/refresh", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: refresh }) });
  const tokens = await jsonBody(rotated);
  if (!rotated.ok) {
    const response = NextResponse.json({ detail: safeDetail(tokens, "Session expired") }, { status: 401 });
    clearSessionCookies(response, request.nextUrl.protocol === "https:");
    return response;
  }
  const current = await backendRequest("/api/v1/auth/me", { headers: bearer(tokens.access_token) });
  const response = NextResponse.json(await jsonBody(current), { status: current.status });
  setSessionCookies(response, tokens.access_token, tokens.refresh_token, request.nextUrl.protocol === "https:");
  return response;
}
