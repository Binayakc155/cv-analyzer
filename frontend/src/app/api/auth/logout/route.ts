import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest } from "@/lib/server/backend";
import { clearSessionCookies } from "@/lib/server/cookies";
import { csrfValid } from "@/lib/server/csrf";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const { refresh, csrf } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  if (refresh) await backendRequest("/api/v1/auth/logout", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: refresh }) });
  const response = new NextResponse(null, { status: 204 });
  clearSessionCookies(response, request.nextUrl.protocol === "https:");
  return response;
}
