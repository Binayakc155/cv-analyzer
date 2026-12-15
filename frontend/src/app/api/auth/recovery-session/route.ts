import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, jsonBody, safeDetail } from "@/lib/server/backend";
import { setSessionCookies } from "@/lib/server/cookies";
import { csrfValid } from "@/lib/server/csrf";
import { isSupabaseAuthMode, SupabaseProviderError, supabaseErrorDetail, supabaseExchangeRecoverySession } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const { csrf } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  if (!isSupabaseAuthMode()) return NextResponse.json({ detail: "Supabase recovery is not enabled." }, { status: 404 });
  try {
    const payload = await request.json();
    const accessToken = String(payload.access_token || "");
    const refreshToken = String(payload.refresh_token || "");
    if (!accessToken || !refreshToken) return NextResponse.json({ detail: "This recovery link is missing a session." }, { status: 401 });
    const tokens = await supabaseExchangeRecoverySession(accessToken, refreshToken);
    const current = await backendRequest("/api/v1/auth/me", { headers: { Authorization: `Bearer ${tokens.access_token}` } });
    const currentBody = await jsonBody(current);
    if (!current.ok) return NextResponse.json({ detail: safeDetail(currentBody, "This Supabase identity is not linked to an application account.") }, { status: current.status === 401 ? 403 : current.status });
    const response = NextResponse.json(currentBody);
    setSessionCookies(response, tokens.access_token, tokens.refresh_token, request.nextUrl.protocol === "https:");
    return response;
  } catch (error) {
    const status = error instanceof SupabaseProviderError && (error.category === "invalid_credentials" || error.category === "invalid_session") ? 401 : 503;
    return NextResponse.json({ detail: supabaseErrorDetail(error, "This recovery link is invalid or expired.") }, { status });
  }
}
