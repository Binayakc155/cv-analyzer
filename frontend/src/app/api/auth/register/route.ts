import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, jsonBody, safeDetail } from "@/lib/server/backend";
import { clearRegistrationProofCookie, setRegistrationProofCookie, setSessionCookies } from "@/lib/server/cookies";
import { csrfValid } from "@/lib/server/csrf";
import { isSupabaseAuthMode, SupabaseProviderError, supabaseEmailRedirect, supabaseErrorDetail, supabasePasswordSignUp } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const { csrf } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  const payload = await request.json();
  if (payload.role !== "candidate" && payload.role !== "employer") return NextResponse.json({ detail: "Only candidate or employer registration is available." }, { status: 422 });
  if (isSupabaseAuthMode()) {
    try {
      const intentResponse = await backendRequest("/api/v1/auth/registration-intent", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email: payload.email, role: payload.role, display_name: payload.display_name, organization_name: payload.organization_name }) });
      const intentBody = await jsonBody(intentResponse) as { registration_proof?: string };
      if (!intentResponse.ok || !intentBody.registration_proof) return NextResponse.json({ detail: safeDetail(intentBody, "Unable to prepare the verified registration.") }, { status: intentResponse.status || 422 });
      const redirect = new URL(supabaseEmailRedirect("/auth/confirm"));
      redirect.searchParams.set("registration_proof", intentBody.registration_proof);
      const tokens = await supabasePasswordSignUp(String(payload.email || ""), String(payload.password || ""), redirect.toString());
      if (!tokens) {
        const response = NextResponse.json({ verification_required: true, message: "Check your email to confirm your account before signing in." }, { status: 201 });
        // Keep the signed role intent server-only while the user completes
        // the email flow. The confirmation query is still used when present,
        // but this same-origin fallback survives providers that drop custom
        // redirect parameters.
        setRegistrationProofCookie(response, intentBody.registration_proof, request.nextUrl.protocol === "https:");
        return response;
      }
      const mapped = await backendRequest("/api/v1/auth/oauth/email", { method: "POST", headers: { Authorization: `Bearer ${tokens.access_token}`, "Content-Type": "application/json" }, body: JSON.stringify({ registration_proof: intentBody.registration_proof }) });
      const body = await jsonBody(mapped);
      if (!mapped.ok) return NextResponse.json({ detail: safeDetail(body, "Unable to create the application profile.") }, { status: mapped.status });
      const response = NextResponse.json(body, { status: 201 });
      setSessionCookies(response, tokens.access_token, tokens.refresh_token, request.nextUrl.protocol === "https:");
      clearRegistrationProofCookie(response, request.nextUrl.protocol === "https:");
      return response;
    } catch (error) {
      const status = error instanceof SupabaseProviderError && error.category === "invalid_credentials" ? 409 : 503;
      return NextResponse.json({ detail: supabaseErrorDetail(error, "Unable to create the Supabase account.") }, { status });
    }
  }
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
