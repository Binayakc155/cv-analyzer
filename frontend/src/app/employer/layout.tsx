import { AppShell } from "@/components/layout/app-shell";
import { ProtectedShell } from "@/components/auth/protected-shell";
export default function EmployerLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <ProtectedShell role="employer"><AppShell expectedRole="employer">{children}</AppShell></ProtectedShell>; }
