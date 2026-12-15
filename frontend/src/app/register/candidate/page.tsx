import { RegistrationForm } from "@/components/auth/auth-form";
import { AuthShell } from "@/components/auth/auth-shell";

export default function CandidateRegisterPage() {
  return (
    <AuthShell eyebrow="CV Analyzer / Candidate" introTitle="Make your experience easier to understand." introCopy="Build a private evidence workspace for your resume, opportunities and learning decisions." panelLabel="Candidate workspace" panelMeta="02 / 02">
      <RegistrationForm role="candidate" />
    </AuthShell>
  );
}
