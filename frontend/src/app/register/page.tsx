import { AccountSelection } from "@/components/auth/account-selection";
import { AuthShell } from "@/components/auth/auth-shell";

export default function RegisterPage() {
  return (
    <AuthShell eyebrow="CV Analyzer / Get started" introTitle="Start with a clearer view." introCopy="Choose the workspace that matches your role. Keep the evidence close, the limitations visible and the next step practical." panelLabel="Workspace setup" panelMeta="01 / 02" wide>
      <AccountSelection />
    </AuthShell>
  );
}
