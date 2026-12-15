"use client";

import { useQueryClient } from "@tanstack/react-query";
import { usePathname, useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { authClient, AuthClientError } from "@/lib/auth/client";
import type { AuthUser, LoginInput, RegisterInput, RegistrationResult } from "@/lib/auth/types";

type AuthState = "loading" | "authenticated" | "unauthenticated";
type AuthContextValue = {
  user: AuthUser | null;
  state: AuthState;
  login: (input: LoginInput) => Promise<AuthUser>;
  register: (input: RegisterInput) => Promise<RegistrationResult>;
  logout: (all?: boolean) => Promise<void>;
  refresh: () => Promise<AuthUser>;
  changePassword: (current: string, next: string) => Promise<void>;
  updateProfile: (body: { display_name?: string; location?: string; organization_name?: string }) => Promise<AuthUser>;
};

const AuthContext = createContext<AuthContextValue | null>(null);
let refreshInFlight: Promise<AuthUser> | null = null;

export function AuthProvider({ children }: Readonly<{ children: React.ReactNode }>) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [state, setState] = useState<AuthState>("loading");
  const queryClient = useQueryClient();
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    void authClient.init();
    void authClient.me().then((nextUser) => { setUser(nextUser); setState("authenticated"); }).catch(() => { setUser(null); setState("unauthenticated"); });
  }, [pathname]);

  const login = useCallback(async (input: LoginInput) => {
    const nextUser = await authClient.login(input);
    setUser(nextUser); setState("authenticated");
    queryClient.clear();
    return nextUser;
  }, [queryClient]);

  const register = useCallback(async (input: RegisterInput) => {
    const result = await authClient.register(input);
    if ("id" in result) {
      setUser(result); setState("authenticated");
      queryClient.clear();
    }
    return result;
  }, [queryClient]);

  const refresh = useCallback(async () => {
    if (!refreshInFlight) refreshInFlight = authClient.refresh().finally(() => { refreshInFlight = null; });
    const nextUser = await refreshInFlight;
    setUser(nextUser); setState("authenticated");
    return nextUser;
  }, []);

  const logout = useCallback(async (all = false) => {
    try { if (all) await authClient.logoutAll(); else await authClient.logout(); }
    catch (error) { if (!(error instanceof AuthClientError) || error.status !== 401) throw error; }
    finally { setUser(null); setState("unauthenticated"); queryClient.clear(); router.push("/login"); }
  }, [queryClient, router]);

  const changePassword = useCallback(async (current: string, next: string) => {
    await authClient.changePassword(current, next);
    setUser(null); setState("unauthenticated"); queryClient.clear(); router.push("/login?reason=password-changed");
  }, [queryClient, router]);

  const updateProfile = useCallback(async (body: { display_name?: string; location?: string; organization_name?: string }) => {
    const nextUser = await authClient.updateProfile(body);
    setUser(nextUser);
    return nextUser;
  }, []);

  const value = useMemo(() => ({ user, state, login, register, logout, refresh, changePassword, updateProfile }), [user, state, login, register, logout, refresh, changePassword, updateProfile]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within AuthProvider");
  return context;
}
