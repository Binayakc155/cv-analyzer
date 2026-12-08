import { NextResponse } from "next/server";
import { setCsrfCookie } from "@/lib/server/cookies";

export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  const response = NextResponse.json({ ok: true });
  setCsrfCookie(response, new URL(request.url).protocol === "https:");
  return response;
}
