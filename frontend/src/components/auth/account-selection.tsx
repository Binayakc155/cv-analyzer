"use client";

import Link from "next/link";
import { ArrowRight, BriefcaseBusiness, Check, FileText, ShieldCheck, UserRound } from "lucide-react";
import { useState } from "react";

const roles = [
  {
    id: "candidate" as const,
    icon: UserRound,
    title: "Candidate",
    description: "Understand your evidence, opportunities and next learning steps.",
    items: ["Resume analysis", "Job recommendations", "Skill-gap review", "Learning roadmap"],
  },
  {
    id: "employer" as const,
    icon: BriefcaseBusiness,
    title: "Employer",
    description: "Review applications with context, evidence and human oversight.",
    items: ["Intelligent screening", "Candidate ranking", "Integrity observations", "Reports and dashboard"],
  },
];

export function AccountSelection() {
  const [selectedRole, setSelectedRole] = useState<"candidate" | "employer">("candidate");
  const selected = roles.find((role) => role.id === selectedRole) ?? roles[0];

  return (
    <div className="auth-v3-form auth-v3-selection">
      <div className="auth-v3-form-header">
        <span className="auth-v3-form-icon"><FileText aria-hidden="true" /></span>
        <div>
          <p className="auth-v3-form-kicker">Choose a starting point</p>
          <h2>Create your workspace</h2>
        </div>
      </div>
      <p className="auth-v3-form-description">Use the role that matches your work. Administrator accounts are provisioned separately.</p>

      <div className="auth-v3-role-list" role="radiogroup" aria-label="Account type">
        {roles.map(({ id, icon: Icon, title, description, items }) => {
          const isSelected = selectedRole === id;
          return (
            <button
              type="button"
              role="radio"
              aria-checked={isSelected}
              className={`auth-v3-role-option${isSelected ? " is-selected" : ""}`}
              key={id}
              onClick={() => setSelectedRole(id)}
            >
              <span className="auth-v3-role-topline">
                <span className="auth-v3-role-icon"><Icon aria-hidden="true" /></span>
                <span className="auth-v3-role-check" aria-hidden="true"><Check /></span>
              </span>
              <span className="auth-v3-role-title">{title}</span>
              <span className="auth-v3-role-description">{description}</span>
              <span className="auth-v3-role-items">
                {items.map((item) => <span key={item}>{item}</span>)}
              </span>
            </button>
          );
        })}
      </div>

      <Link className="auth-v3-submit auth-v3-submit-link" href={`/register/${selected.id}`}>
        Continue as {selected.title.toLowerCase()} <ArrowRight aria-hidden="true" />
      </Link>
      <p className="auth-v3-form-switch">Already registered? <Link href="/login">Sign in</Link></p>
      <p className="auth-v3-privacy-line"><ShieldCheck aria-hidden="true" /> Session tokens remain in HttpOnly cookies.</p>
    </div>
  );
}
