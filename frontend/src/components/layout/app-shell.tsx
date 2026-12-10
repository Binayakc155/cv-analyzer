"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { BarChart3, BriefcaseBusiness, FileCheck2, FileText, Gauge, GraduationCap, Menu, Search, Settings, ShieldCheck, Sparkles, UserRound, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { useAuth } from "@/providers/auth-provider";
import type { AuthRole } from "@/lib/auth/cookies";

const candidateNav = [
  ["Overview", "/candidate", Gauge], ["My resumes", "/candidate/resumes", FileText], ["Skills", "/candidate/skills", Sparkles], ["Browse jobs", "/candidate/jobs", Search], ["Job matching", "/candidate/matching", BarChart3], ["Recommended jobs", "/candidate/recommendations", Sparkles], ["Applications", "/candidate/applications", BriefcaseBusiness], ["Resume review", "/candidate/review", FileCheck2], ["Skill gaps", "/candidate/gaps", Sparkles], ["Learning roadmap", "/candidate/roadmap", GraduationCap], ["Reports", "/candidate/reports", FileText], ["Settings", "/candidate/settings", Settings],
] as const;
const candidateNavGroups = [
  { label: "Overview", links: candidateNav.slice(0, 1) },
  { label: "Resume intelligence", links: candidateNav.slice(1, 3).concat(candidateNav.slice(7, 8)) },
  { label: "Job discovery", links: candidateNav.slice(3, 6) },
  { label: "Applications", links: candidateNav.slice(6, 7) },
  { label: "Career development", links: candidateNav.slice(8, 10) },
  { label: "Reports & account", links: candidateNav.slice(10, 12) },
] as const;
const employerNav = [
  ["Overview", "/employer", Gauge], ["Job management", "/employer/jobs", BriefcaseBusiness], ["Applications", "/employer/applications", FileText], ["Candidate ranking", "/employer/ranking", BarChart3], ["Resume review", "/employer/review", FileCheck2], ["Recruitment analytics", "/employer/analytics", BarChart3], ["Reports", "/employer/reports", FileText], ["Settings", "/employer/settings", Settings],
] as const;
const adminNav = [
  ["Overview", "/admin", Gauge], ["User management", "/admin/users", UserRound], ["System health", "/admin/health", ShieldCheck], ["AI model monitoring", "/admin/models", Sparkles], ["Audit logs", "/admin/audit", FileText], ["Operational reports", "/admin/reports", BarChart3], ["Settings", "/admin/settings", Settings],
] as const;
const employerNavGroups = [
  { label: "Overview", links: employerNav.slice(0, 1) },
  { label: "Recruitment", links: employerNav.slice(1, 5) },
  { label: "Insights & reports", links: employerNav.slice(5, 7) },
  { label: "Account", links: employerNav.slice(7, 8) },
] as const;
const adminNavGroups = [
  { label: "Overview", links: adminNav.slice(0, 1) },
  { label: "Operations", links: adminNav.slice(1, 5) },
  { label: "Reports & account", links: adminNav.slice(5, 7) },
] as const;

function focusableElements(container: HTMLElement) {
  return Array.from(container.querySelectorAll<HTMLElement>("a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex='-1'])"));
}

export function AppShell({ children, expectedRole = "candidate", role: legacyRole }: { children: React.ReactNode; expectedRole?: AuthRole; role?: string }) {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const pathname = usePathname();
  const menuButtonRef = useRef<HTMLButtonElement>(null);
  const closeButtonRef = useRef<HTMLButtonElement>(null);
  const asideRef = useRef<HTMLElement>(null);
  const wasOpen = useRef(false);
  const role = user?.role ?? expectedRole;
  const navigation = role === "employer" ? employerNav : role === "administrator" ? adminNav : candidateNav;
  const roleLabel = legacyRole ?? (role === "employer" ? "Employer portal" : role === "administrator" ? "Administrator portal" : "Candidate portal");

  useEffect(() => {
    if (open) closeButtonRef.current?.focus();
    else if (wasOpen.current) menuButtonRef.current?.focus();
    wasOpen.current = open;
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        setOpen(false);
        return;
      }
      if (event.key !== "Tab" || !asideRef.current) return;
      const focusable = focusableElements(asideRef.current);
      if (!focusable.length) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [open]);

  const renderLink = ([label, href, Icon]: readonly [string, string, typeof Gauge]) => <Link key={href} href={href} onClick={() => setOpen(false)} aria-current={pathname === href ? "page" : undefined} className={cn("flex items-center gap-3 rounded-md px-3 py-2.5 text-sm transition-colors duration-150", pathname === href ? "bg-primary/10 font-medium text-primary" : "text-muted-foreground hover:bg-accent hover:text-foreground")}><Icon className="h-4 w-4" aria-hidden="true" />{label}</Link>;
  const groupedNavigation = role === "candidate" ? candidateNavGroups : role === "employer" ? employerNavGroups : adminNavGroups;
  return <div className="min-h-screen bg-background"><aside ref={asideRef} id="primary-navigation" className={cn("motion-drawer fixed inset-y-0 left-0 z-40 w-64 overflow-y-auto border-r bg-card lg:translate-x-0", open ? "translate-x-0" : "-translate-x-full")} aria-label={roleLabel}><div className="flex h-16 items-center justify-between border-b px-5"><Link href="/" className="flex items-center gap-2 font-semibold"><span className="grid h-8 w-8 place-items-center rounded-md bg-primary text-primary-foreground"><Sparkles className="h-4 w-4" /></span>CV Analyzer</Link><Button ref={closeButtonRef} variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(false)} aria-label="Close navigation"><X className="h-4 w-4" /></Button></div><div className="px-3 py-5 pb-24"><p className="px-3 pb-3 text-xs font-medium uppercase tracking-[0.16em] text-muted-foreground">{roleLabel}</p><nav className="space-y-4" aria-label="Primary navigation">{groupedNavigation.map((group) => <div key={group.label}><p className="px-3 pb-1 text-[0.65rem] font-semibold uppercase tracking-[0.14em] text-muted-foreground/80">{group.label}</p><div className="space-y-1">{group.links.map(renderLink)}</div></div>)}</nav></div><div className="absolute bottom-0 w-full border-t bg-card p-4"><div className="flex items-center gap-3"><div className="grid h-9 w-9 place-items-center rounded-full bg-muted"><UserRound className="h-4 w-4 text-muted-foreground" /></div><div className="min-w-0"><p className="truncate text-sm font-medium">{user?.email ?? "Signed-in user"}</p><p className="truncate text-xs capitalize text-muted-foreground">{role}</p></div></div></div></aside><div className="lg:pl-64"><header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b bg-background/95 px-4 backdrop-blur sm:px-6"><Button ref={menuButtonRef} variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(true)} aria-label="Open navigation" aria-expanded={open} aria-controls="primary-navigation"><Menu className="h-5 w-5" /></Button><div className="hidden text-sm text-muted-foreground lg:block">{roleLabel}<span className="mx-2 text-border" aria-hidden="true">/</span><span className="text-foreground">{navigation.find(([, href]) => href === pathname)?.[0] ?? "Workspace"}</span></div><div className="ml-auto flex items-center gap-1"><ThemeToggle /><Link href={`/${role}/settings`.replace("administrator", "admin")}><Button variant="ghost" size="icon" aria-label="Open settings"><Settings className="h-4 w-4" /></Button></Link><Button variant="ghost" size="sm" onClick={() => void logout()} aria-label="Sign out">Sign out</Button></div></header><main className="mx-auto max-w-7xl p-4 sm:p-6 lg:p-8">{children}</main></div>{open && <button className="mobile-nav-overlay fixed inset-0 z-30 bg-black/20 lg:hidden" aria-label="Close navigation overlay" onClick={() => setOpen(false)} />}</div>;
}
