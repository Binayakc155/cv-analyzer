import { Suspense } from "react";
import { AuthShell } from "@/components/auth/auth-shell";
import { VerifyEmailPage } from "@/components/auth/email-auth-pages";

export default function VerifyEmailRoute() { return <AuthShell eyebrow="CV Analyzer / Confirm" introTitle="Keep your account yours." introCopy="Email confirmation protects the account before any private workspace is opened." panelLabel="Email confirmation" panelMeta="01 / 01"><Suspense fallback={<p>Checking confirmation link…</p>}><VerifyEmailPage /></Suspense></AuthShell>; }
