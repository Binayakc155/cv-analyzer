import { LoginForm } from "@/components/auth/auth-form";
import { AuthShell } from "@/components/auth/auth-shell";

export default function LoginPage() {
  return (
    <AuthShell eyebrow="CV Analyzer / Access" introTitle="Return to the evidence." introCopy="A focused workspace for understanding resumes, opportunities and the decisions that still need a person in the loop." panelLabel="Account access" panelMeta="01 / 02">
      <LoginForm />
    </AuthShell>
  );
}
