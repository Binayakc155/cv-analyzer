import { NextRequest, NextResponse } from "next/server";
import { backendRequest, jsonBody, safeDetail } from "@/lib/server/backend";
import { setSessionCookies } from "@/lib/server/cookies";
import { googleOAuthEnabled, SupabaseProviderError, supabaseExchangeOAuthCode, supabaseErrorDetail } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

export async function GET(request: NextRequest) {
  if (!googleOAuthEnabled()) return NextResponse.redirect(new URL("/login?oauth=disabled", request.url));
  const error = request.nextUrl.searchParams.get("error");
  const code = request.nextUrl.searchParams.get("code");
  const state = request.nextUrl.searchParams.get("state");
  const expectedState = request.cookies.get("cv_oauth_state")?.value;
  const verifier = request.cookies.get("cv_oauth_verifier")?.value;
  if (error || !code || !state || !expectedState || state !== expectedState || !verifier) return NextResponse.redirect(new URL("/login?oauth=invalid", request.url));
  try {
    const tokens = await supabaseExchangeOAuthCode(code, verifier);
    const current = await backendRequest("/api/v1/auth/oauth/google", { method: "POST", headers: { Authorization: `Bearer ${tokens.access_token}`, "Content-Type": "application/json" }, body: "{}" });
    const body = await jsonBody(current);
    if (!current.ok) return NextResponse.redirect(new URL(`/login?oauth=denied&reason=${encodeURIComponent(safeDetail(body, "Google identity is not eligible for a candidate account."))}`, request.url));
    const response = NextResponse.redirect(new URL("/candidate", request.url));
    setSessionCookies(response, tokens.access_token, tokens.refresh_token, request.nextUrl.protocol === "https:");
    response.cookies.set("cv_oauth_state", "", { httpOnly: true, sameSite: "lax", secure: request.nextUrl.protocol === "https:", path: "/auth/callback", maxAge: 0 });
    response.cookies.set("cv_oauth_verifier", "", { httpOnly: true, sameSite: "lax", secure: request.nextUrl.protocol === "https:", path: "/auth/callback", maxAge: 0 });
    return response;
  } catch (caught) {
    const detail = supabaseErrorDetail(caught, "Google sign-in is temporarily unavailable.");
    const status = caught instanceof SupabaseProviderError && caught.category === "invalid_credentials" ? "invalid" : "unavailable";
    return NextResponse.redirect(new URL(`/login?oauth=${status}&reason=${encodeURIComponent(detail)}`, request.url));
  }
}
