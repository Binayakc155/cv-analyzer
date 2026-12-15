import { NextRequest, NextResponse } from "next/server";
import { setSessionCookies } from "@/lib/server/cookies";
import { backendRequest, jsonBody, safeDetail } from "@/lib/server/backend";
import { isSupabaseAuthMode, supabaseEmailRedirect, supabaseVerifyOtp, SupabaseProviderError } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

const allowedDestinations = new Set(["/verify-email", "/reset-password", "/login"]);

function safeDestination(request: NextRequest, candidate: string | null) {
  const site = new URL(supabaseEmailRedirect("/auth/confirm"));
  const value = candidate || "/login";
  const target = new URL(value, site);
  if (target.origin !== site.origin || !allowedDestinations.has(target.pathname)) return new URL("/login", site);
  return target;
}

export async function GET(request: NextRequest) {
  const fallback = new URL("/login", request.nextUrl.origin);
  if (!isSupabaseAuthMode()) return NextResponse.redirect(fallback);
  const tokenHash = request.nextUrl.searchParams.get("token_hash") || request.nextUrl.searchParams.get("token") || "";
  const type = request.nextUrl.searchParams.get("type");
  const destination = safeDestination(request, request.nextUrl.searchParams.get("next") || request.nextUrl.searchParams.get("redirect_to"));
  if (!tokenHash || (type !== "email" && type !== "recovery")) {
    return NextResponse.redirect(new URL("/login?auth_error=invalid_link", request.nextUrl.origin));
  }
  try {
    const session = await supabaseVerifyOtp(tokenHash, type);
    if (type === "email") {
      const mapped = await backendRequest("/api/v1/auth/oauth/email", { method: "POST", headers: { Authorization: `Bearer ${session.access_token}` } });
      if (!mapped.ok) return NextResponse.redirect(new URL(`/login?auth_error=identity&detail=${encodeURIComponent(safeDetail(await jsonBody(mapped), "Application identity setup failed."))}`, request.nextUrl.origin));
    }
    destination.searchParams.set("provider", "supabase");
    if (type === "email") destination.searchParams.set("status", "confirmed");
    const response = NextResponse.redirect(destination);
    setSessionCookies(response, session.access_token, session.refresh_token, request.nextUrl.protocol === "https:");
    return response;
  } catch (error) {
    const code = error instanceof SupabaseProviderError && error.category === "rate_limited" ? "rate_limited" : "invalid_link";
    return NextResponse.redirect(new URL(`/login?auth_error=${code}`, request.nextUrl.origin));
  }
}
