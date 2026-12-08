import { NextRequest, NextResponse } from "next/server";
import { ACCESS_COOKIE, REFRESH_COOKIE, type AuthRole } from "@/lib/auth/cookies";

const protectedAreas: Record<string, AuthRole> = { candidate: "candidate", employer: "employer", admin: "administrator" };

function cookieValue(request: NextRequest, name: string) { return request.cookies.get(name)?.value; }
function cookieOptions(request: NextRequest, path: string, maxAge: number) { return { httpOnly: true, sameSite: "lax" as const, secure: request.nextUrl.protocol === "https:", path, maxAge }; }

export async function middleware(request: NextRequest) {
  const area = request.nextUrl.pathname.split("/")[1];
  const expected = protectedAreas[area];
  if (!expected) return NextResponse.next();
  const access = cookieValue(request, ACCESS_COOKIE);
  const refresh = cookieValue(request, REFRESH_COOKIE);
  const backend = (process.env.BACKEND_API_BASE_URL || process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
  let user: { role?: string } | null = null;
  let replacement: { access_token: string; refresh_token: string } | null = null;
  try {
    if (access) { const response = await fetch(`${backend}/api/v1/auth/me`, { headers: { Authorization: `Bearer ${access}` }, cache: "no-store" }); if (response.ok) user = await response.json(); }
    if (!user && refresh) { const response = await fetch(`${backend}/api/v1/auth/refresh`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: refresh }), cache: "no-store" }); if (response.ok) replacement = await response.json(); if (replacement) { const current = await fetch(`${backend}/api/v1/auth/me`, { headers: { Authorization: `Bearer ${replacement.access_token}` }, cache: "no-store" }); if (current.ok) user = await current.json(); } }
  } catch { user = null; }
  if (!user) { const login = new URL("/login", request.url); login.searchParams.set("next", `/${area}`); return NextResponse.redirect(login); }
  if (user.role !== expected) return NextResponse.redirect(new URL(`/${user.role === "administrator" ? "admin" : user.role}`, request.url));
  const response = NextResponse.next();
  if (replacement) { response.cookies.set(ACCESS_COOKIE, replacement.access_token, cookieOptions(request, "/", 15 * 60)); response.cookies.set(REFRESH_COOKIE, replacement.refresh_token, cookieOptions(request, "/api/auth", 7 * 24 * 60 * 60)); }
  return response;
}

export const config = { matcher: ["/candidate/:path*", "/employer/:path*", "/admin/:path*"] };
