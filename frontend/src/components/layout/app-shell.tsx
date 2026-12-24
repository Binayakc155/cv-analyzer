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

// Candidate navigation intentionally exposes the five primary modules only.
// The existing analysis routes remain available for deep links and backward
// compatibility, but are presented inside the relevant primary module.
const candidateNav = [
  ["Dashboard", "/candidate", Gauge],
  ["My Resume", "/candidate/resumes", FileText],
  ["Find Jobs", "/candidate/jobs", Search],
  ["My Applications", "/candidate/applications", BriefcaseBusiness],
  ["My Profile", "/candidate/settings", UserRound],
] as const;
const candidateNavGroups = [
  { label: "Candidate workspace", links: candidateNav.slice(0, 4) },
  { label: "Account", links: candidateNav.slice(4, 5) },
] as const;
const employerNav = [
  ["Dashboard", "/employer", Gauge], ["Manage Jobs", "/employer/jobs", BriefcaseBusiness], ["Applicants", "/employer/applications", FileText], ["AI Candidate Screening", "/employer/ranking", BarChart3], ["Resume Integrity", "/employer/review", FileCheck2], ["Recruitment Reports", "/employer/reports", FileText], ["Organization Profile", "/employer/settings", Settings],
] as const;
const adminNav = [
  ["Overview", "/admin", Gauge], ["User management", "/admin/users", UserRound], ["System health", "/admin/health", ShieldCheck], ["AI model monitoring", "/admin/models", Sparkles], ["Audit logs", "/admin/audit", FileText], ["Operational reports", "/admin/reports", BarChart3], ["Settings", "/admin/settings", Settings],
] as const;
const employerNavGroups = [
  { label: "Recruitment workspace", links: employerNav.slice(0, 6) },
  { label: "Account", links: employerNav.slice(6, 7) },
] as const;
const adminNavGroups = [
  { label: "Workspace", links: adminNav.slice(0, 2) },
  { label: "Infrastructure", links: adminNav.slice(2, 4) },
  { label: "Governance", links: adminNav.slice(4, 6) },
  { label: "Account", links: adminNav.slice(6, 7) },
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
  const isCandidatePortal = role === "candidate" && !legacyRole;
  const isEmployerPortal = role === "employer" && !legacyRole;
  const isAdminPortal = role === "administrator" && !legacyRole;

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

  const renderLink = ([label, href, Icon]: readonly [string, string, typeof Gauge]) => <Link key={href} href={href} onClick={() => setOpen(false)} aria-current={pathname === href ? "page" : undefined} className={cn(isCandidatePortal && "candidate-v3-nav-link", isEmployerPortal && "employer-v3-nav-link", isAdminPortal && "admin-v3-nav-link", "flex items-center gap-3 rounded-md px-3 py-2.5 text-sm transition-colors duration-150", pathname === href ? "bg-primary/10 font-medium text-primary" : "text-muted-foreground hover:bg-accent hover:text-foreground")}><Icon className="h-4 w-4" aria-hidden="true" />{label}</Link>;
  const groupedNavigation = role === "candidate" ? candidateNavGroups : role === "employer" ? employerNavGroups : adminNavGroups;
  return <div className={cn("min-h-screen bg-background", isCandidatePortal && "candidate-v3-shell", isEmployerPortal && "employer-v3-shell", isAdminPortal && "admin-v3-shell")}><aside ref={asideRef} id="primary-navigation" className={cn("motion-drawer fixed inset-y-0 left-0 z-40 w-64 overflow-y-auto border-r bg-card lg:translate-x-0", isCandidatePortal && "candidate-v3-sidebar", isEmployerPortal && "employer-v3-sidebar", isAdminPortal && "admin-v3-sidebar", open ? "translate-x-0" : "-translate-x-full")} aria-label={roleLabel}><div className={cn("flex h-16 items-center justify-between border-b px-5", isCandidatePortal && "candidate-v3-brandbar", isEmployerPortal && "employer-v3-brandbar", isAdminPortal && "admin-v3-brandbar")}><Link href="/" className={cn("flex items-center gap-2 font-semibold", isCandidatePortal && "candidate-v3-brand", isEmployerPortal && "employer-v3-brand", isAdminPortal && "admin-v3-brand")}><span className={cn("grid h-8 w-8 place-items-center rounded-md bg-primary text-primary-foreground", isCandidatePortal && "candidate-v3-logo", isEmployerPortal && "employer-v3-logo", isAdminPortal && "admin-v3-logo")}><Sparkles className="h-4 w-4" /></span>CV Analyzer</Link><Button ref={closeButtonRef} variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(false)} aria-label="Close navigation"><X className="h-4 w-4" /></Button></div><div className={cn("px-3 py-5 pb-24", isCandidatePortal && "candidate-v3-sidebar-body", isEmployerPortal && "employer-v3-sidebar-body", isAdminPortal && "admin-v3-sidebar-body")}><p className="px-3 pb-3 text-xs font-medium uppercase tracking-[0.16em] text-muted-foreground">{roleLabel}</p><nav className="space-y-4" aria-label="Primary navigation">{groupedNavigation.map((group) => <div key={group.label}><p className={cn("px-3 pb-1 text-[0.65rem] font-semibold uppercase tracking-[0.14em] text-muted-foreground/80", isCandidatePortal && "candidate-v3-group-label", isEmployerPortal && "employer-v3-group-label", isAdminPortal && "admin-v3-group-label")}>{group.label}</p><div className="space-y-1">{group.links.map(renderLink)}</div></div>)}</nav></div><div className={cn("absolute bottom-0 w-full border-t bg-card p-4", isCandidatePortal && "candidate-v3-account", isEmployerPortal && "employer-v3-account", isAdminPortal && "admin-v3-account")}><div className="flex items-center gap-3"><div className="grid h-9 w-9 place-items-center rounded-full bg-muted"><UserRound className="h-4 w-4 text-muted-foreground" /></div><div className="min-w-0"><p className="truncate text-sm font-medium">{user?.email ?? "Signed-in user"}</p><p className="truncate text-xs capitalize text-muted-foreground">{role}</p></div></div></div></aside><div className={cn("lg:pl-64", isCandidatePortal && "candidate-v3-content", isEmployerPortal && "employer-v3-content", isAdminPortal && "admin-v3-content")}><header className={cn("sticky top-0 z-30 flex h-16 items-center justify-between border-b bg-background/95 px-4 backdrop-blur sm:px-6", isCandidatePortal && "candidate-v3-header", isEmployerPortal && "employer-v3-header", isAdminPortal && "admin-v3-header")}><Button ref={menuButtonRef} variant="ghost" size="icon" className="lg:hidden" onClick={() => setOpen(true)} aria-label="Open navigation" aria-expanded={open} aria-controls="primary-navigation"><Menu className="h-5 w-5" /></Button><div className={cn("hidden text-sm text-muted-foreground lg:block", isCandidatePortal && "candidate-v3-location", isEmployerPortal && "employer-v3-location", isAdminPortal && "admin-v3-location")}>{roleLabel}<span className="mx-2 text-border" aria-hidden="true">/</span><span className="text-foreground">{navigation.find(([, href]) => href === pathname)?.[0] ?? "Workspace"}</span></div><div className="ml-auto flex items-center gap-1"><ThemeToggle /><Link href={`/${role}/settings`.replace("administrator", "admin")}><Button variant="ghost" size="icon" aria-label="Open settings"><Settings className="h-4 w-4" /></Button></Link><Button variant="ghost" size="sm" onClick={() => void logout()} aria-label="Sign out">Sign out</Button></div></header><main className={cn("mx-auto max-w-7xl p-4 sm:p-6 lg:p-8", isCandidatePortal && "candidate-v3-main", isEmployerPortal && "employer-v3-main", isAdminPortal && "admin-v3-main")}>{children}</main></div>{open && <button className={cn("mobile-nav-overlay fixed inset-0 z-30 bg-black/20 lg:hidden", isCandidatePortal && "candidate-v3-overlay", isEmployerPortal && "employer-v3-overlay", isAdminPortal && "admin-v3-overlay")} aria-label="Close navigation overlay" onClick={() => setOpen(false)} />}</div>;
}
