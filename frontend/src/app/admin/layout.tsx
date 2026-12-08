import { AppShell } from "@/components/layout/app-shell";
export default function AdminLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <AppShell role="Administrator portal">{children}</AppShell>; }
