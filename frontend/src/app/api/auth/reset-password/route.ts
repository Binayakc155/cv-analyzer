import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, jsonBody } from "@/lib/server/backend";
import { clearSessionCookies } from "@/lib/server/cookies";
import { csrfValid } from "@/lib/server/csrf";
import { isSupabaseAuthMode, SupabaseProviderError, supabaseErrorDetail, supabaseUpdatePassword } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const { csrf } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  if (isSupabaseAuthMode()) {
    const { access } = await authCookies();
    if (!access) return NextResponse.json({ detail: "This recovery session is missing or expired." }, { status: 401 });
    try {
      const payload = await request.json();
      await supabaseUpdatePassword(access, String(payload.new_password || ""));
    } catch (error) {
      const status = error instanceof SupabaseProviderError && error.category === "invalid_session" ? 401 : 503;
      return NextResponse.json({ detail: supabaseErrorDetail(error, "This recovery session is invalid or expired.") }, { status });
    }
    const response = new NextResponse(null, { status: 204 });
    clearSessionCookies(response, request.nextUrl.protocol === "https:");
    return response;
  }
  const response = await backendRequest("/api/v1/auth/reset-password", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(await request.json()) });
  if (response.status === 204) return new NextResponse(null, { status: 204 });
  return NextResponse.json(await jsonBody(response), { status: response.status });
}
