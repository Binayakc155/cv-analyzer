import { RegistrationForm } from "@/components/auth/auth-form";
import { AuthShell } from "@/components/auth/auth-shell";

export default function EmployerRegisterPage() {
  return (
    <AuthShell eyebrow="CV Analyzer / Employer" introTitle="Review context, not just keywords." introCopy="Create a workspace for jobs and explicitly authorized candidate review, with people responsible for the final call." panelLabel="Employer workspace" panelMeta="02 / 02">
      <RegistrationForm role="employer" />
    </AuthShell>
  );
}
