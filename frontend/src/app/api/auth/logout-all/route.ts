import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, bearer } from "@/lib/server/backend";
import { clearSessionCookies } from "@/lib/server/cookies";
import { csrfValid } from "@/lib/server/csrf";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const { access, csrf } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  if (access) await backendRequest("/api/v1/auth/logout-all", { method: "POST", headers: bearer(access) });
  const response = new NextResponse(null, { status: 204 });
  clearSessionCookies(response, request.nextUrl.protocol === "https:");
  return response;
}
