import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, jsonBody, safeDetail } from "@/lib/server/backend";
import { clearRegistrationProofCookie, setSessionCookies } from "@/lib/server/cookies";
import { csrfValid } from "@/lib/server/csrf";
import { isSupabaseAuthMode, SupabaseProviderError, supabaseErrorDetail, supabaseExchangeRecoverySession } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const { csrf, registrationProof } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  if (!isSupabaseAuthMode()) return NextResponse.json({ detail: "Supabase email authentication is not enabled." }, { status: 404 });
  try {
    const payload = await request.json();
    const tokens = await supabaseExchangeRecoverySession(String(payload.access_token || ""), String(payload.refresh_token || ""));
    const mapped = await backendRequest("/api/v1/auth/oauth/email", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${tokens.access_token}`,
        ...(registrationProof ? { "Content-Type": "application/json" } : {}),
      },
      ...(registrationProof ? { body: JSON.stringify({ registration_proof: registrationProof }) } : {}),
    });
    const body = await jsonBody(mapped);
    if (!mapped.ok) return NextResponse.json({ detail: safeDetail(body, "Unable to create the application profile.") }, { status: mapped.status });
    const response = NextResponse.json(body);
    setSessionCookies(response, tokens.access_token, tokens.refresh_token, request.nextUrl.protocol === "https:");
    clearRegistrationProofCookie(response, request.nextUrl.protocol === "https:");
    return response;
  } catch (error) {
    const status = error instanceof SupabaseProviderError && (error.category === "invalid_credentials" || error.category === "invalid_session") ? 401 : 503;
    return NextResponse.json({ detail: supabaseErrorDetail(error, "This confirmation link is invalid or expired.") }, { status });
  }
}
