import { AppShell } from "@/components/layout/app-shell";
import { ProtectedShell } from "@/components/auth/protected-shell";
export default function AdminLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <ProtectedShell role="administrator"><AppShell expectedRole="administrator">{children}</AppShell></ProtectedShell>; }
