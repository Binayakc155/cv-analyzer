import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, bearer } from "@/lib/server/backend";
import { clearSessionCookies } from "@/lib/server/cookies";
import { csrfValid } from "@/lib/server/csrf";
import { isSupabaseAuthMode, SupabaseProviderError, supabaseErrorDetail, supabaseSignOut } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const { access, csrf } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  if (isSupabaseAuthMode()) {
    if (!access) return NextResponse.json({ detail: "Your session has expired. Sign in again." }, { status: 401 });
    try { await supabaseSignOut(access); }
    catch (error) {
      if (!(error instanceof SupabaseProviderError && error.category === "invalid_session")) return NextResponse.json({ detail: supabaseErrorDetail(error, "Unable to sign out all sessions.") }, { status: 502 });
    }
  } else if (access) await backendRequest("/api/v1/auth/logout-all", { method: "POST", headers: bearer(access) });
  const response = new NextResponse(null, { status: 204 });
  clearSessionCookies(response, request.nextUrl.protocol === "https:");
  return response;
}
