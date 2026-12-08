"use client";

import { useQuery } from "@tanstack/react-query";
import { Activity, Database } from "lucide-react";
import { AppShell } from "@/components/layout/app-shell";
import { PageHeading } from "@/components/dashboard/page-heading";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { StatusNotice } from "@/components/ui/status-notice";
import { getDatabaseHealth, getHealth } from "@/lib/api/health";
import { queryKeys } from "@/lib/api/query-keys";

export default function HealthPage() {
  const health = useQuery({ queryKey: queryKeys.health, queryFn: getHealth });
  const database = useQuery({ queryKey: queryKeys.databaseHealth, queryFn: getDatabaseHealth });
  return <AppShell role="System preview"><PageHeading eyebrow="Operations" title="Backend connectivity" description="This page uses the documented health endpoints and never displays credentials or query data." /><div className="grid gap-6 md:grid-cols-2"><HealthCard title="API liveness" icon={<Activity className="h-5 w-5" />} query={health} /><HealthCard title="Database readiness" icon={<Database className="h-5 w-5" />} query={database} /></div><div className="mt-6"><StatusNotice title="Connectivity is live data" review>When the FastAPI server is unavailable, this page intentionally reports an error rather than showing sample health results.</StatusNotice></div></AppShell>;
}

function HealthCard({ title, icon, query }: { title: string; icon: React.ReactNode; query: ReturnType<typeof useQuery<Record<string, string>>> }) {
  return <Card><CardHeader className="flex-row items-center justify-between"><CardTitle className="flex items-center gap-2">{icon}{title}</CardTitle>{query.isSuccess ? <Badge tone="success">Operational</Badge> : <Badge tone={query.isPending ? "neutral" : "danger"}>{query.isPending ? "Checking" : "Unavailable"}</Badge>}</CardHeader><CardContent>{query.isPending ? <Skeleton className="h-16 w-full" /> : query.isError ? <p className="text-sm text-muted-foreground">The backend could not be reached at the configured API URL.</p> : <pre className="overflow-auto rounded-md bg-muted p-3 text-xs">{JSON.stringify(query.data, null, 2)}</pre>}</CardContent></Card>;
}
