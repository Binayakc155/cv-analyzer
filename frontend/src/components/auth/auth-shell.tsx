"use client";

import Link from "next/link";
import { ArrowUpRight, Check, FileSearch, ShieldCheck, Sparkles } from "lucide-react";
import type { ReactNode } from "react";
import { ThemeToggle } from "@/components/layout/theme-toggle";

type AuthShellProps = {
  children: ReactNode;
  eyebrow: string;
  introTitle: string;
  introCopy: string;
  panelLabel: string;
  panelMeta?: string;
  wide?: boolean;
};

const principles = [
  { label: "Review-first intelligence", icon: FileSearch },
  { label: "Evidence stays visible", icon: Check },
  { label: "People stay in control", icon: ShieldCheck },
];

export function AuthShell({ children, eyebrow, introTitle, introCopy, panelLabel, panelMeta, wide = false }: AuthShellProps) {
  return (
    <main className="auth-v3-page">
      <div className="auth-v3-grid" aria-hidden="true" />
      <header className="auth-v3-topbar">
        <Link href="/" className="auth-v3-brand" aria-label="CV Analyzer home">
          <span className="auth-v3-brand-mark"><Sparkles aria-hidden="true" /></span>
          <span>CV Analyzer</span>
        </Link>
        <div className="auth-v3-top-actions">
          <ThemeToggle />
          <Link href="/" className="auth-v3-home-link">
            Back to home <ArrowUpRight aria-hidden="true" />
          </Link>
        </div>
      </header>

      <div className={`auth-v3-layout${wide ? " is-wide" : ""}`}>
        <section className="auth-v3-intro" aria-labelledby="auth-intro-title">
          <p className="auth-v3-eyebrow">{eyebrow}</p>
          <h1 id="auth-intro-title">{introTitle}</h1>
          <p className="auth-v3-intro-copy">{introCopy}</p>
          <div className="auth-v3-principles" aria-label="CV Analyzer principles">
            {principles.map(({ label, icon: Icon }) => (
              <div className="auth-v3-principle" key={label}>
                <Icon aria-hidden="true" />
                <span>{label}</span>
              </div>
            ))}
          </div>
          <p className="auth-v3-prototype-note">
            <span aria-hidden="true" />
            Research prototype · human review remains part of every important decision
          </p>
        </section>

        <section className="auth-v3-panel" aria-label={panelLabel}>
          <div className="auth-v3-panel-meta">
            <span>{panelLabel}</span>
            {panelMeta && <span>{panelMeta}</span>}
          </div>
          {children}
        </section>
      </div>
    </main>
  );
}
