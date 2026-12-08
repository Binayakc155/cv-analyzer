import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, bearer, jsonBody, safeDetail } from "@/lib/server/backend";
import { clearSessionCookies } from "@/lib/server/cookies";
import { csrfValid } from "@/lib/server/csrf";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const { access, csrf } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  if (!access) return NextResponse.json({ detail: "Authentication required" }, { status: 401 });
  const responseFromBackend = await backendRequest("/api/v1/auth/change-password", { method: "POST", headers: { "Content-Type": "application/json", ...bearer(access) }, body: JSON.stringify(await request.json()) });
  if (!responseFromBackend.ok) return NextResponse.json({ detail: safeDetail(await jsonBody(responseFromBackend), "Unable to change password.") }, { status: responseFromBackend.status });
  const response = new NextResponse(null, { status: 204 });
  clearSessionCookies(response, request.nextUrl.protocol === "https:");
  return response;
}
