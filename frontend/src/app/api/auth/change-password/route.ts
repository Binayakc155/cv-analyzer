import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, bearer, jsonBody, safeDetail } from "@/lib/server/backend";
import { clearSessionCookies } from "@/lib/server/cookies";
import { csrfValid } from "@/lib/server/csrf";
import { isSupabaseAuthMode, SupabaseProviderError, supabaseErrorDetail, supabaseGetUser, supabasePasswordSignIn, supabaseRefreshSession, supabaseSignOut, supabaseUpdatePassword } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const { access, refresh, csrf } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  const payload = await request.json() as { current_password?: unknown; new_password?: unknown };
  if (!access && !refresh) return NextResponse.json({ detail: "Authentication required" }, { status: 401 });
  if (isSupabaseAuthMode()) {
    try {
      let activeAccess = access;
      let trusted;
      try { trusted = await supabaseGetUser(activeAccess!); }
      catch (error) {
        if (!(error instanceof SupabaseProviderError && error.category === "invalid_session" && refresh)) throw error;
        activeAccess = (await supabaseRefreshSession(refresh)).access_token;
        trusted = await supabaseGetUser(activeAccess);
      }
      const backendIdentity = await backendRequest("/api/v1/auth/me", { headers: bearer(activeAccess!) });
      if (!backendIdentity.ok) return NextResponse.json({ detail: "Your session has expired. Sign in again." }, { status: 401 });
      const identityBody = await jsonBody(backendIdentity) as { email?: string } | null;
      if (!trusted.email || identityBody?.email?.toLowerCase() !== trusted.email.toLowerCase()) return NextResponse.json({ detail: "Authenticated identity could not be verified." }, { status: 401 });
      if (typeof payload.current_password !== "string" || typeof payload.new_password !== "string") return NextResponse.json({ detail: "Current and new passwords are required." }, { status: 400 });
      const verification = await supabasePasswordSignIn(trusted.email, payload.current_password);
      const verifiedIdentity = await supabaseGetUser(verification.access_token);
      if (verifiedIdentity.id !== trusted.id) return NextResponse.json({ detail: "Authenticated identity could not be verified." }, { status: 401 });
      await supabaseUpdatePassword(verification.access_token, payload.new_password, payload.current_password);
      try { await supabaseSignOut(verification.access_token); }
      catch (error) {
        // A successful password update may invalidate the just-used session;
        // cookies are still cleared below. Do not misreport that as a failed
        // password change, but surface other provider failures.
        if (!(error instanceof SupabaseProviderError && error.category === "invalid_session")) throw error;
      }
    } catch (error) {
      const detail = error instanceof SupabaseProviderError ? supabaseErrorDetail(error, "Unable to change password.") : "Supabase authentication is temporarily unavailable.";
      const status = error instanceof SupabaseProviderError && (error.category === "invalid_credentials" || error.category === "invalid_request") ? 400 : error instanceof SupabaseProviderError && error.category === "invalid_session" ? 401 : 502;
      return NextResponse.json({ detail }, { status });
    }
  } else {
    if (!access) return NextResponse.json({ detail: "Your session has expired. Sign in again." }, { status: 401 });
    const responseFromBackend = await backendRequest("/api/v1/auth/change-password", { method: "POST", headers: { "Content-Type": "application/json", ...bearer(access) }, body: JSON.stringify(payload) });
    if (!responseFromBackend.ok) return NextResponse.json({ detail: safeDetail(await jsonBody(responseFromBackend), "Unable to change password.") }, { status: responseFromBackend.status });
  }
  const response = new NextResponse(null, { status: 204 });
  clearSessionCookies(response, request.nextUrl.protocol === "https:");
  return response;
}
