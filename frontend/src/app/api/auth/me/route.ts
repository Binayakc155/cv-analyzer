import { NextRequest, NextResponse } from "next/server";
import { backendRequest, authCookies, bearer, jsonBody, safeDetail } from "@/lib/server/backend";
import { clearSessionCookies, setSessionCookies } from "@/lib/server/cookies";
import { REFRESH_COOKIE } from "@/lib/auth/cookies";

export const dynamic = "force-dynamic";

export async function GET(request: NextRequest) {
  const { access, refresh } = await authCookies();
  if (!access && !refresh) return NextResponse.json({ detail: "Authentication required" }, { status: 401 });
  let current = await backendRequest("/api/v1/auth/me", { headers: bearer(access) });
  if (current.ok) return NextResponse.json(await jsonBody(current));
  if (!refresh) {
    const response = NextResponse.json({ detail: "Session expired" }, { status: 401 });
    clearSessionCookies(response, request.nextUrl.protocol === "https:");
    return response;
  }
  const rotated = await backendRequest("/api/v1/auth/refresh", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: refresh }) });
  const tokens = await jsonBody(rotated);
  if (!rotated.ok) {
    const response = NextResponse.json({ detail: safeDetail(tokens, "Session expired") }, { status: 401 });
    clearSessionCookies(response, request.nextUrl.protocol === "https:");
    return response;
  }
  current = await backendRequest("/api/v1/auth/me", { headers: bearer(tokens.access_token) });
  const response = NextResponse.json(await jsonBody(current), { status: current.status });
  setSessionCookies(response, tokens.access_token, tokens.refresh_token, request.nextUrl.protocol === "https:");
  return response;
}
