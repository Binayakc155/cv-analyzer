import { NextRequest, NextResponse } from "next/server";
import { authCookies, backendRequest, jsonBody } from "@/lib/server/backend";
import { csrfValid } from "@/lib/server/csrf";

export const dynamic = "force-dynamic";

export async function POST(request: NextRequest) {
  const { csrf } = await authCookies();
  if (!csrfValid(request, csrf)) return NextResponse.json({ detail: "CSRF validation failed." }, { status: 403 });
  const response = await backendRequest("/api/v1/auth/verify-email", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(await request.json()) });
  return NextResponse.json(await jsonBody(response), { status: response.status });
}
