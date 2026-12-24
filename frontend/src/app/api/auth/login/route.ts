import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, jsonBody, safeDetail } from "@/lib/server/backend";
import { clearRegistrationProofCookie, setSessionCookies, setCsrfCookie } from "@/lib/server/cookies";
import { isSupabaseAuthMode, SupabaseProviderError, supabaseErrorDetail, supabasePasswordSignIn } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const payload = await request.json();
  if (isSupabaseAuthMode()) {
    try {
      const tokens = await supabasePasswordSignIn(String(payload.email || ""), String(payload.password || ""));
      // A user may have confirmed the Supabase account outside our callback
      // (for example from the dashboard).  Provision/resolve the local link
      // from the verified JWT subject before reading the application user.
      // The backend endpoint verifies the JWT and never links by email alone.
      const { registrationProof } = await authCookies();
      const mapped = await backendRequest("/api/v1/auth/oauth/email", { method: "POST", headers: { Authorization: `Bearer ${tokens.access_token}`, ...(registrationProof ? { "Content-Type": "application/json" } : {}) }, ...(registrationProof ? { body: JSON.stringify({ registration_proof: registrationProof }) } : {}) });
      const mappedBody = await jsonBody(mapped);
      if (!mapped.ok) return NextResponse.json({ detail: safeDetail(mappedBody, "This Supabase identity is not linked to an application account.") }, { status: mapped.status === 401 ? 403 : mapped.status });
      const response = NextResponse.json(mappedBody);
      setSessionCookies(response, tokens.access_token, tokens.refresh_token, request.nextUrl.protocol === "https:");
      clearRegistrationProofCookie(response, request.nextUrl.protocol === "https:");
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
