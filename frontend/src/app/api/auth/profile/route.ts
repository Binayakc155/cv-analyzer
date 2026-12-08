import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, bearer, jsonBody, safeDetail } from "@/lib/server/backend";
import { csrfValid } from "@/lib/server/csrf";

export const dynamic = "force-dynamic";

export async function PATCH(request: NextRequest) {
  const { access, csrf } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  if (!access) return NextResponse.json({ detail: "Authentication required" }, { status: 401 });
  const updated = await backendRequest("/api/v1/users/me", { method: "PATCH", headers: { "Content-Type": "application/json", ...bearer(access) }, body: JSON.stringify(await request.json()) });
  const body = await jsonBody(updated);
  if (!updated.ok) return NextResponse.json({ detail: safeDetail(body, "Unable to update profile.") }, { status: updated.status });
  return NextResponse.json(body);
}

