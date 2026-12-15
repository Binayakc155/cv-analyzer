import { Suspense } from "react";
import { AuthShell } from "@/components/auth/auth-shell";
import { ResetPasswordPage } from "@/components/auth/email-auth-pages";

export default function ResetPasswordRoute() { return <AuthShell eyebrow="CV Analyzer / Recovery" introTitle="Set a new password." introCopy="The recovery link is single-use and existing sessions are revoked after a successful reset." panelLabel="Password recovery" panelMeta="01 / 01"><Suspense fallback={<p>Loading recovery form…</p>}><ResetPasswordPage /></Suspense></AuthShell>; }
