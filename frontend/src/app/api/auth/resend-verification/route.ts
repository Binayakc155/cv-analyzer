import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, jsonBody } from "@/lib/server/backend";
import { csrfValid } from "@/lib/server/csrf";
import { isSupabaseAuthMode, supabaseEmailRedirect, supabaseErrorDetail, supabaseResendConfirmation } from "@/lib/server/supabase-auth";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const { csrf } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  if (isSupabaseAuthMode()) {
    try {
      const payload = await request.json();
      await supabaseResendConfirmation(String(payload.email || ""), supabaseEmailRedirect("/verify-email"));
    } catch (error) {
      return NextResponse.json({ detail: supabaseErrorDetail(error, "Unable to resend confirmation.") }, { status: 503 });
    }
    return NextResponse.json({ message: "If the account can receive confirmation email, a message will be sent shortly." });
  }
  const response = await backendRequest("/api/v1/auth/resend-verification", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(await request.json()) });
  return NextResponse.json(await jsonBody(response), { status: response.status });
}
