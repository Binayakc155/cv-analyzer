"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { authClient, AuthClientError } from "@/lib/auth/client";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

const passwordMessage = "Use at least 12 characters with uppercase, lowercase, and a number.";

function FlowShell({ title, children }: { title: string; children: React.ReactNode }) {
  return <div className="auth-v3-form"><div className="auth-v3-form-header"><div><p className="auth-v3-form-kicker">Account security</p><h2>{title}</h2></div></div>{children}</div>;
}

function Message({ value, error = false }: { value: string; error?: boolean }) {
  return value ? <p className={error ? "auth-v3-server-error" : "auth-v3-password-help"} role="status">{value}</p> : null;
}

export function VerifyEmailPage() {
  const params = useSearchParams();
  const router = useRouter();
  const token = params.get("token") || "";
  const supabaseConfirmed = params.get("provider") === "supabase" && params.get("status") === "confirmed";
  const pending = params.get("status") === "pending";
  const [message, setMessage] = useState("Confirming your email…");
  const [error, setError] = useState(false);
  useEffect(() => {
    if (supabaseConfirmed) { setMessage("Your email is confirmed. You can sign in now."); return; }
    if (pending) { setMessage("Check your email for a confirmation link. We will not open your workspace until the link is used."); return; }
    const hash = window.location.hash.startsWith("#") ? window.location.hash.slice(1) : "";
    const fragment = new URLSearchParams(hash);
    const accessToken = fragment.get("access_token") || "";
    const refreshToken = fragment.get("refresh_token") || "";
    const fragmentType = fragment.get("type");
    if (accessToken && refreshToken && (fragmentType === "signup" || fragmentType === "email")) {
      setMessage("Securing your confirmed session…");
      void authClient.exchangeEmailSession(accessToken, refreshToken).then(() => {
        window.history.replaceState(null, "", "/verify-email?provider=supabase&status=confirmed");
        setMessage("Your email is confirmed. You can sign in now.");
      }).catch((reason) => { setMessage(reason instanceof AuthClientError ? reason.message : "This confirmation link is invalid or expired."); setError(true); });
      return;
    }
    if (!token) { setMessage("The confirmation link is missing a token."); setError(true); return; }
    router.replace("/verify-email");
    void authClient.verifyEmail(token).then((result) => setMessage(result.message)).catch((reason) => { setMessage(reason instanceof AuthClientError ? reason.message : "This confirmation link is invalid or expired."); setError(true); });
  }, [pending, router, supabaseConfirmed, token]);
  return <FlowShell title="Confirm your email"><Message value={message} error={error} /><p className="auth-v3-form-switch"><Link href="/login">Return to sign in</Link> · <Link href="/resend-verification">Resend confirmation</Link></p></FlowShell>;
}

export function ResendVerificationPage() {
  const [email, setEmail] = useState(""); const [message, setMessage] = useState(""); const [error, setError] = useState(false); const [busy, setBusy] = useState(false);
  async function submit(event: React.FormEvent) { event.preventDefault(); setBusy(true); setMessage(""); setError(false); try { const result = await authClient.resendVerification(email); setMessage(result.message); } catch (reason) { setMessage(reason instanceof AuthClientError ? reason.message : "Unable to resend confirmation."); setError(true); } finally { setBusy(false); } }
  return <FlowShell title="Resend confirmation"><p className="auth-v3-form-description">Enter your address. The response is intentionally the same whether an account exists.</p><form className="auth-v3-form-fields" onSubmit={submit}><label htmlFor="resend-email">Email</label><Input id="resend-email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} /><Button type="submit" disabled={busy}>{busy ? "Sending…" : "Resend email"}</Button></form><Message value={message} error={error} /><p className="auth-v3-form-switch"><Link href="/login">Return to sign in</Link></p></FlowShell>;
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState(""); const [message, setMessage] = useState(""); const [error, setError] = useState(false); const [busy, setBusy] = useState(false);
  async function submit(event: React.FormEvent) { event.preventDefault(); setBusy(true); setMessage(""); setError(false); try { const result = await authClient.forgotPassword(email); setMessage(result.message); } catch (reason) { setMessage(reason instanceof AuthClientError ? reason.message : "Unable to process recovery request."); setError(true); } finally { setBusy(false); } }
  return <FlowShell title="Recover your password"><p className="auth-v3-form-description">Enter your address. We will not reveal whether an account exists.</p><form className="auth-v3-form-fields" onSubmit={submit}><label htmlFor="forgot-email">Email</label><Input id="forgot-email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} /><Button type="submit" disabled={busy}>{busy ? "Sending…" : "Send recovery email"}</Button></form><Message value={message} error={error} /><p className="auth-v3-form-switch"><Link href="/login">Return to sign in</Link></p></FlowShell>;
}

export function ResetPasswordPage() {
  const params = useSearchParams(); const router = useRouter(); const [token, setToken] = useState(""); const [password, setPassword] = useState(""); const [confirmation, setConfirmation] = useState(""); const [message, setMessage] = useState(""); const [error, setError] = useState(false); const [busy, setBusy] = useState(false); const [fragmentSessionReady, setFragmentSessionReady] = useState(false); const supabaseMode = params.get("provider") === "supabase" || fragmentSessionReady;
  useEffect(() => {
    const next = params.get("token") || "";
    if (next) { setToken(next); router.replace("/reset-password"); return; }
    if (params.get("provider") === "supabase") { setFragmentSessionReady(true); return; }
    const hash = window.location.hash.startsWith("#") ? window.location.hash.slice(1) : "";
    const fragment = new URLSearchParams(hash);
    const accessToken = fragment.get("access_token") || "";
    const refreshToken = fragment.get("refresh_token") || "";
    if (!accessToken || !refreshToken || fragment.get("type") !== "recovery") return;
    setMessage("Securing your recovery session…");
    void authClient.exchangeRecoverySession(accessToken, refreshToken).then(() => {
      window.history.replaceState(null, "", "/reset-password?provider=supabase");
      setFragmentSessionReady(true);
      setMessage("");
    }).catch((reason) => {
      setMessage(reason instanceof AuthClientError ? reason.message : "This recovery link is invalid or expired.");
      setError(true);
    });
  }, [params, router]);
  async function submit(event: React.FormEvent) { event.preventDefault(); setMessage(""); setError(false); if (password.length < 12 || !/[A-Z]/.test(password) || !/[a-z]/.test(password) || !/[0-9]/.test(password)) { setMessage(passwordMessage); setError(true); return; } if (password !== confirmation) { setMessage("Passwords must match."); setError(true); return; } setBusy(true); try { await authClient.resetPassword(token, password); setMessage("Your password was reset. Existing sessions were signed out. You can sign in again."); } catch (reason) { setMessage(reason instanceof AuthClientError ? reason.message : "This recovery link is invalid or expired."); setError(true); } finally { setBusy(false); } }
  return <FlowShell title="Choose a new password"><form className="auth-v3-form-fields" onSubmit={submit}><label htmlFor="reset-password">New password</label><Input id="reset-password" type="password" autoComplete="new-password" required value={password} onChange={(event) => setPassword(event.target.value)} /><label htmlFor="reset-confirmation">Confirm password</label><Input id="reset-confirmation" type="password" autoComplete="new-password" required value={confirmation} onChange={(event) => setConfirmation(event.target.value)} /><p className="auth-v3-password-help">{passwordMessage}</p><Button type="submit" disabled={busy || (!supabaseMode && !token)}>{busy ? "Resetting…" : "Reset password"}</Button></form><Message value={message} error={error} /><p className="auth-v3-form-switch"><Link href="/login">Return to sign in</Link></p></FlowShell>;
}
