import { NextRequest, NextResponse } from "next/server";
import { backendRequest, jsonBody, safeDetail } from "@/lib/server/backend";
import { setSessionCookies, setCsrfCookie } from "@/lib/server/cookies";
import { isSupabaseAuthMode, SupabaseProviderError, supabaseErrorDetail, supabasePasswordSignIn } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const payload = await request.json();
  if (isSupabaseAuthMode()) {
    try {
      const tokens = await supabasePasswordSignIn(String(payload.email || ""), String(payload.password || ""));
      const current = await backendRequest("/api/v1/auth/me", { headers: { Authorization: `Bearer ${tokens.access_token}` } });
      const currentBody = await jsonBody(current);
      if (!current.ok) return NextResponse.json({ detail: safeDetail(currentBody, "This Supabase identity is not linked to an application account.") }, { status: current.status === 401 ? 403 : current.status });
      const response = NextResponse.json(currentBody);
      setSessionCookies(response, tokens.access_token, tokens.refresh_token, request.nextUrl.protocol === "https:");
      return response;
    } catch (error) {
      const status = error instanceof SupabaseProviderError && error.category === "invalid_credentials" ? 401 : 503;
      return NextResponse.json({ detail: supabaseErrorDetail(error, "Unable to sign in.") }, { status });
    }
  }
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
