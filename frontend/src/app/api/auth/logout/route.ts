import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest } from "@/lib/server/backend";
import { clearSessionCookies } from "@/lib/server/cookies";
import { csrfValid } from "@/lib/server/csrf";
import { isSupabaseAuthMode, supabaseSignOut } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const { access, refresh, csrf } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  if (isSupabaseAuthMode()) {
    if (access) {
      try { await supabaseSignOut(access); } catch { /* cookies are still cleared; the provider session remains subject to its normal expiry */ }
    }
  } else if (refresh) await backendRequest("/api/v1/auth/logout", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: refresh }) });
  const response = new NextResponse(null, { status: 204 });
  clearSessionCookies(response, request.nextUrl.protocol === "https:");
  return response;
}
