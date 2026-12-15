import { AuthShell } from "@/components/auth/auth-shell";
import { ForgotPasswordPage } from "@/components/auth/email-auth-pages";

export default function ForgotPasswordRoute() { return <AuthShell eyebrow="CV Analyzer / Recovery" introTitle="Get back to your workspace." introCopy="Password recovery uses a single-use, expiring link and never confirms whether an address is registered." panelLabel="Password recovery" panelMeta="01 / 01"><ForgotPasswordPage /></AuthShell>; }
