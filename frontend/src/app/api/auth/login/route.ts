import { NextRequest, NextResponse } from "next/server";
import { backendRequest, jsonBody, safeDetail } from "@/lib/server/backend";
import { setSessionCookies, setCsrfCookie } from "@/lib/server/cookies";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const payload = await request.json();
  const login = await backendRequest("/api/v1/auth/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const body = await jsonBody(login);
  if (!login.ok) return NextResponse.json({ detail: safeDetail(body, "Unable to sign in.") }, { status: login.status });
  const response = NextResponse.json(await currentUser(body.access_token));
  setSessionCookies(response, body.access_token, body.refresh_token, request.nextUrl.protocol === "https:");
  return response;
}

async function currentUser(access: string) {
  const response = await backendRequest("/api/v1/auth/me", { headers: { Authorization: `Bearer ${access}` } });
  return jsonBody(response);
}
