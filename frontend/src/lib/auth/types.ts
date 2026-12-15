import type { AuthRole } from "@/lib/auth/cookies";

export type AuthUser = {
  id: string;
  email: string;
  role: AuthRole;
  status: string;
  created_at: string;
};

export type RegisterInput = {
  email: string;
  password: string;
  role: "candidate" | "employer";
  display_name?: string;
  organization_name?: string;
};

export type RegistrationResult = AuthUser | { verification_required: true; message: string };

export type LoginInput = { email: string; password: string };
