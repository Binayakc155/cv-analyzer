"use client";

import Link from "next/link";
import { ArrowRight, BriefcaseBusiness, FileText, Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

type CandidatePortalMode = "overview" | "resumes" | "skills" | "jobs" | "matching" | "recommendations" | "applications" | "review" | "gaps" | "roadmap" | "reports";

const titleToMode: Record<string, CandidatePortalMode> = {
  "Candidate overview": "overview", "My resumes": "resumes", "Skill analysis": "skills", "Browse jobs": "jobs",
  "Job matching": "matching", "Recommended jobs": "recommendations", Applications: "applications", "Resume review": "review",
  "Skill gaps": "gaps", "Learning roadmap": "roadmap", Reports: "reports",
};

const nextActions: Record<CandidatePortalMode, { label: string; href: string; icon: typeof FileText }[]> = {
  overview: [
    { label: "Manage resumes", href: "/candidate/resumes", icon: FileText },
    { label: "Browse jobs", href: "/candidate/jobs", icon: BriefcaseBusiness },
  ],
  resumes: [{ label: "Review skills", href: "/candidate/skills", icon: Sparkles }],
  skills: [{ label: "Compare with a job", href: "/candidate/matching", icon: ArrowRight }],
  jobs: [{ label: "View recommendations", href: "/candidate/recommendations", icon: Sparkles }],
  matching: [{ label: "Review skill gaps", href: "/candidate/gaps", icon: Sparkles }],
  recommendations: [{ label: "Review applications", href: "/candidate/applications", icon: BriefcaseBusiness }],
  applications: [{ label: "Open reports", href: "/candidate/reports", icon: FileText }],
  review: [{ label: "Return to resumes", href: "/candidate/resumes", icon: FileText }],
  gaps: [{ label: "Open learning roadmap", href: "/candidate/roadmap", icon: ArrowRight }],
  roadmap: [{ label: "Review skill gaps", href: "/candidate/gaps", icon: Sparkles }],
  reports: [{ label: "Return to overview", href: "/candidate", icon: ArrowRight }],
};

export function CandidatePageIntro({ mode, title, description, eyebrow = "Candidate workspace", status = "Review required" }: { mode?: CandidatePortalMode; title: string; description: string; eyebrow?: string; status?: string }) {
  const activeMode = mode ?? titleToMode[title] ?? "overview";
  return <div className="candidate-v3-page-intro mb-8 space-y-4">
    <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <nav aria-label="Breadcrumb" className="candidate-v3-breadcrumb mb-3 text-xs font-medium text-muted-foreground">
          <Link className="hover:text-foreground hover:underline" href="/candidate">Candidate workspace</Link>
          <span className="mx-2" aria-hidden="true">/</span>
          <span aria-current="page">{title}</span>
        </nav>
        <p className="candidate-v3-page-kicker mb-2 text-xs font-semibold uppercase tracking-[0.16em] text-primary">{eyebrow}</p>
        <h1 className="candidate-v3-page-title text-2xl font-semibold tracking-tight sm:text-3xl">{title}</h1>
        <p className="mt-2 max-w-2xl text-sm leading-6 text-muted-foreground">{description}</p>
      </div>
      <Badge tone="warning" className="candidate-v3-review-badge self-start sm:self-auto">{status}</Badge>
    </div>
    <div className="candidate-v3-signal-strip flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-surface-subtle px-4 py-3">
      <div className="flex items-start gap-3 text-sm">
        <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-primary" aria-hidden="true" />
        <p><span className="font-medium">Evidence-led workspace.</span> <span className="text-muted-foreground">AI results are review signals, not verified facts or hiring decisions.</span></p>
      </div>
      <div className="flex flex-wrap gap-2" aria-label="Suggested next actions">
        {nextActions[activeMode].map(({ label, href, icon: Icon }) => <Link key={href} href={href} className={cn(buttonVariants({ size: "sm", variant: "outline" }))}><Icon className="h-4 w-4" aria-hidden="true" />{label}</Link>)}
      </div>
    </div>
  </div>;
}
