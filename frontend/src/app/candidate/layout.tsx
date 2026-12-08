import { AppShell } from "@/components/layout/app-shell";
import { ProtectedShell } from "@/components/auth/protected-shell";
export default function CandidateLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <ProtectedShell role="candidate"><AppShell expectedRole="candidate">{children}</AppShell></ProtectedShell>; }
