import Link from "next/link";
import { ArrowRight, ShieldCheck } from "lucide-react";
import { cn } from "@/lib/utils";

type PortalRole = "employer" | "administrator";

const contextCopy: Record<PortalRole, { label: string; description: string }> = {
  employer: {
    label: "Employer workspace",
    description: "Review persisted recruitment signals and authorized candidate evidence.",
  },
  administrator: {
    label: "Operations workspace",
    description: "Monitor service readiness and account operations without private candidate content.",
  },
};

const actions: Record<PortalRole, Record<string, Array<{ label: string; href: string }>>> = {
  employer: {
    overview: [{ label: "Manage jobs", href: "/employer/jobs" }, { label: "Review applications", href: "/employer/applications" }],
    jobs: [{ label: "Review applications", href: "/employer/applications" }, { label: "Open ranking", href: "/employer/ranking" }],
    applications: [{ label: "Review shared resumes", href: "/employer/review" }, { label: "Open ranking", href: "/employer/ranking" }],
    ranking: [{ label: "Review shared resumes", href: "/employer/review" }, { label: "Open reports", href: "/employer/reports" }],
    review: [{ label: "Back to applications", href: "/employer/applications" }, { label: "Open ranking", href: "/employer/ranking" }],
    analytics: [{ label: "Open reports", href: "/employer/reports" }, { label: "View overview", href: "/employer" }],
    reports: [{ label: "View analytics", href: "/employer/analytics" }, { label: "View overview", href: "/employer" }],
  },
  administrator: {
    overview: [{ label: "Check system health", href: "/admin/health" }, { label: "Manage users", href: "/admin/users" }],
    users: [{ label: "Review audit logs", href: "/admin/audit" }, { label: "Check health", href: "/admin/health" }],
    health: [{ label: "Review model status", href: "/admin/models" }, { label: "Open reports", href: "/admin/reports" }],
    models: [{ label: "Check system health", href: "/admin/health" }, { label: "Review audit logs", href: "/admin/audit" }],
    audit: [{ label: "Manage users", href: "/admin/users" }, { label: "Open reports", href: "/admin/reports" }],
    reports: [{ label: "Check system health", href: "/admin/health" }, { label: "View overview", href: "/admin" }],
  },
};

export function PortalContext({ role, mode }: { role: PortalRole; mode: string }) {
  const copy = contextCopy[role];
  const links = actions[role][mode] ?? [];
  return (
    <div className={cn("mb-6 space-y-3", role === "employer" && "employer-v3-context", role === "administrator" && "admin-v3-context")}>
      <nav aria-label="Breadcrumb" className="text-xs text-muted-foreground">
        <ol className="flex flex-wrap items-center gap-2">
          <li>{copy.label}</li>
          <li aria-hidden="true">/</li>
          <li className="font-medium text-foreground">{mode.replaceAll("_", " ")}</li>
        </ol>
      </nav>
      <div className="flex flex-col gap-4 rounded-xl border border-primary/15 bg-primary/[0.04] p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex gap-3">
          <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-primary" aria-hidden="true" />
          <div>
            <p className="text-sm font-semibold">{copy.label}</p>
            <p className="mt-1 max-w-2xl text-sm text-muted-foreground">{copy.description}</p>
          </div>
        </div>
        {links.length > 0 && (
          <div className="flex flex-wrap gap-2" aria-label="Contextual actions">
            {links.map((link, index) => (
              <Link key={link.href} href={link.href} className={cn("inline-flex items-center gap-1.5 rounded-md px-3 py-2 text-sm font-medium transition-colors hover:bg-primary/10 hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring", index === 0 ? "text-primary" : "text-muted-foreground")}>
                {link.label}<ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
