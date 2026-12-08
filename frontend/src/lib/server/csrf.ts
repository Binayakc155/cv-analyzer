import type { NextRequest } from "next/server";
import { CSRF_COOKIE } from "@/lib/auth/cookies";

export function csrfValid(request: NextRequest, expected: string | undefined) {
  const supplied = request.headers.get("x-csrf-token");
  const origin = request.headers.get("origin");
  const hostOrigin = `${request.nextUrl.protocol}//${request.headers.get("host") ?? request.nextUrl.host}`;
  const configuredOrigin = process.env.FRONTEND_ORIGIN?.replace(/\/$/, "");
  const allowedOrigins = [request.nextUrl.origin, hostOrigin, configuredOrigin].filter((value): value is string => Boolean(value));
  return Boolean(expected && supplied && supplied === expected && origin && allowedOrigins.includes(origin));
}
