"use client";

import { useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/providers/auth-provider";
import type { AuthRole } from "@/lib/auth/cookies";

const homeForRole: Record<AuthRole, string> = { candidate: "/candidate", employer: "/employer", administrator: "/admin" };

export function ProtectedShell({ role, children }: Readonly<{ role: AuthRole; children: React.ReactNode }>) {
  const { user, state } = useAuth();
  const router = useRouter();
  const pathname = usePathname();
  useEffect(() => {
    if (state === "unauthenticated") router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    else if (state === "authenticated" && user && user.role !== role) router.replace(homeForRole[user.role]);
  }, [pathname, role, router, state, user]);
  if (state !== "authenticated" || !user || user.role !== role) return <div className="grid min-h-[50vh] place-items-center text-sm text-muted-foreground">Checking your secure session…</div>;
  return <>{children}</>;
}

