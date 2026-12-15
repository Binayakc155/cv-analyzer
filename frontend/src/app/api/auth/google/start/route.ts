import { createHash, randomBytes } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { googleOAuthEnabled, supabaseGoogleAuthorizeUrl } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

function callbackUrl(request: NextRequest) {
  return process.env.SUPABASE_OAUTH_CALLBACK_URL || `${request.nextUrl.origin}/auth/callback`;
}

export async function GET(request: NextRequest) {
  if (!googleOAuthEnabled()) return NextResponse.json({ detail: "Google sign-in is not enabled for this environment." }, { status: 404 });
  const state = randomBytes(32).toString("base64url");
  const verifier = randomBytes(48).toString("base64url");
  const challenge = createHash("sha256").update(verifier).digest("base64url");
  const response = NextResponse.redirect(supabaseGoogleAuthorizeUrl(callbackUrl(request), state, challenge));
  const secure = request.nextUrl.protocol === "https:";
  response.cookies.set("cv_oauth_state", state, { httpOnly: true, sameSite: "lax", secure, path: "/auth/callback", maxAge: 600 });
  response.cookies.set("cv_oauth_verifier", verifier, { httpOnly: true, sameSite: "lax", secure, path: "/auth/callback", maxAge: 600 });
  return response;
}
