import { randomUUID } from "node:crypto";
import type { NextResponse } from "next/server";
import { ACCESS_COOKIE, ACCESS_MAX_AGE, CSRF_COOKIE, REFRESH_COOKIE, REFRESH_MAX_AGE, REGISTRATION_PROOF_COOKIE, REGISTRATION_PROOF_MAX_AGE } from "@/lib/auth/cookies";

export function setSessionCookies(response: NextResponse, access: string, refresh: string, secure = false) {
  response.cookies.set(ACCESS_COOKIE, access, { httpOnly: true, sameSite: "lax", secure, path: "/", maxAge: ACCESS_MAX_AGE });
  response.cookies.set(REFRESH_COOKIE, refresh, { httpOnly: true, sameSite: "lax", secure, path: "/api/auth", maxAge: REFRESH_MAX_AGE });
  response.cookies.set(CSRF_COOKIE, randomUUID(), { httpOnly: false, sameSite: "lax", secure, path: "/", maxAge: REFRESH_MAX_AGE });
}

export function clearSessionCookies(response: NextResponse, secure = false) {
  response.cookies.set(ACCESS_COOKIE, "", { httpOnly: true, sameSite: "lax", secure, path: "/", maxAge: 0 });
  response.cookies.set(REFRESH_COOKIE, "", { httpOnly: true, sameSite: "lax", secure, path: "/api/auth", maxAge: 0 });
  response.cookies.set(CSRF_COOKIE, "", { httpOnly: false, sameSite: "lax", secure, path: "/", maxAge: 0 });
}

export function setCsrfCookie(response: NextResponse, secure = false) {
  response.cookies.set(CSRF_COOKIE, randomUUID(), { httpOnly: false, sameSite: "lax", secure, path: "/", maxAge: REFRESH_MAX_AGE });
}

export function setRegistrationProofCookie(response: NextResponse, proof: string, secure = false) {
  response.cookies.set(REGISTRATION_PROOF_COOKIE, proof, { httpOnly: true, sameSite: "lax", secure, path: "/", maxAge: REGISTRATION_PROOF_MAX_AGE });
}

export function clearRegistrationProofCookie(response: NextResponse, secure = false) {
  response.cookies.set(REGISTRATION_PROOF_COOKIE, "", { httpOnly: true, sameSite: "lax", secure, path: "/", maxAge: 0 });
}
