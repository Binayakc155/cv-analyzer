import { AuthShell } from "@/components/auth/auth-shell";
import { ResendVerificationPage } from "@/components/auth/email-auth-pages";

export default function ResendVerificationRoute() { return <AuthShell eyebrow="CV Analyzer / Confirm" introTitle="Need another link?" introCopy="Request a fresh confirmation message without revealing account existence." panelLabel="Email confirmation" panelMeta="01 / 01"><ResendVerificationPage /></AuthShell>; }
