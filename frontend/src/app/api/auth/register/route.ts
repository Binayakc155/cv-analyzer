import { NextRequest, NextResponse } from "next/server";
import { backendRequest, jsonBody, safeDetail } from "@/lib/server/backend";
import { setSessionCookies } from "@/lib/server/cookies";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const payload = await request.json();
  if (payload.role !== "candidate" && payload.role !== "employer") return NextResponse.json({ detail: "Only candidate or employer registration is available." }, { status: 422 });
  const registration = await backendRequest("/api/v1/auth/register", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const registered = await jsonBody(registration);
  if (!registration.ok) return NextResponse.json({ detail: safeDetail(registered, "Unable to create the account.") }, { status: registration.status });
  const login = await backendRequest("/api/v1/auth/login", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: payload.email, password: payload.password }) });
  const tokens = await jsonBody(login);
  if (!login.ok) return NextResponse.json({ detail: "Account created. Sign in to continue." }, { status: 502 });
  const response = NextResponse.json(await currentUser(tokens.access_token), { status: 201 });
  setSessionCookies(response, tokens.access_token, tokens.refresh_token, request.nextUrl.protocol === "https:");
  return response;
}

async function currentUser(access: string) {
  const response = await backendRequest("/api/v1/auth/me", { headers: { Authorization: `Bearer ${access}` } });
  return jsonBody(response);
}
