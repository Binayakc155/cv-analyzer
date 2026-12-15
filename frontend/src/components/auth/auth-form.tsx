"use client";

import Link from "next/link";
import { Eye, EyeOff, LockKeyhole, Mail, ShieldCheck } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { AuthClientError } from "@/lib/auth/client";
import type { RegisterInput } from "@/lib/auth/types";
import { useAuth } from "@/providers/auth-provider";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

const passwordMessage = "Use at least 12 characters with uppercase, lowercase, and a number.";
const passwordSchema = z.string().min(12, passwordMessage).regex(/[A-Z]/, passwordMessage).regex(/[a-z]/, passwordMessage).regex(/[0-9]/, passwordMessage);
const loginSchema = z.object({ email: z.string().email("Enter a valid email address."), password: z.string().min(1, "Enter your password.") });
const registerSchema = z.object({ email: z.string().email("Enter a valid email address."), password: passwordSchema, confirmation: z.string().min(1, "Confirm your password."), display_name: z.string().max(200).optional(), organization_name: z.string().max(255).optional() }).refine((value) => value.password === value.confirmation, { path: ["confirmation"], message: "Passwords must match." });

type FormValues = { email: string; password: string; confirmation?: string; display_name?: string; organization_name?: string };

function Field({ id, label, error, children }: { id: string; label: string; error?: string; children: ReactNode }) {
  return (
    <div className="auth-v3-field">
      <label htmlFor={id}>{label}</label>
      {children}
      {error && <span className="auth-v3-field-error" role="alert">{error}</span>}
    </div>
  );
}

function PasswordField({ id, label, value, onChange, error, placeholder, autoComplete }: { id: string; label: string; value: string; onChange: (value: string) => void; error?: string; placeholder?: string; autoComplete: string }) {
  const [visible, setVisible] = useState(false);
  return (
    <Field id={id} label={label} error={error}>
      <span className="auth-v3-password-wrap">
        <LockKeyhole className="auth-v3-input-icon" aria-hidden="true" />
        <Input id={id} className="auth-v3-input auth-v3-input-with-icon auth-v3-input-with-action" type={visible ? "text" : "password"} value={value} onChange={(event) => onChange(event.target.value)} placeholder={placeholder} autoComplete={autoComplete} />
        <button type="button" className="auth-v3-password-toggle" onClick={() => setVisible((current) => !current)} aria-label={visible ? "Hide password" : "Show password"}>
          {visible ? <EyeOff aria-hidden="true" /> : <Eye aria-hidden="true" />}
        </button>
      </span>
    </Field>
  );
}

function FormHeader({ icon, kicker, title, description }: { icon: ReactNode; kicker: string; title: string; description: string }) {
  return (
    <div className="auth-v3-form-header">
      <span className="auth-v3-form-icon">{icon}</span>
      <div>
        <p className="auth-v3-form-kicker">{kicker}</p>
        <h2>{title}</h2>
      </div>
      <p className="auth-v3-form-description">{description}</p>
    </div>
  );
}

export function LoginForm() {
  const { login } = useAuth();
  const router = useRouter();
  const [serverError, setServerError] = useState("");
  const form = useForm<FormValues>({ defaultValues: { email: "", password: "" } });
  const submit = form.handleSubmit(async (values) => {
    setServerError("");
    const parsed = loginSchema.safeParse(values);
    if (!parsed.success) { parsed.error.issues.forEach((issue) => form.setError(issue.path[0] as "email" | "password", { message: issue.message })); return; }
    try { const user = await login(parsed.data); router.push(user.role === "administrator" ? "/admin" : `/${user.role}`); }
    catch (error) { setServerError(error instanceof AuthClientError ? error.message : "The backend is unavailable. Try again shortly."); }
  });

  return (
    <div className="auth-v3-form">
      <FormHeader icon={<LockKeyhole aria-hidden="true" />} kicker="Secure sign in" title="Welcome back" description="Continue to your evidence workspace." />
      <form className="auth-v3-form-fields" onSubmit={submit} noValidate>
        <Field id="login-email" label="Email" error={form.formState.errors.email?.message}>
          <span className="auth-v3-input-wrap">
            <Mail className="auth-v3-input-icon" aria-hidden="true" />
            <Input id="login-email" className="auth-v3-input auth-v3-input-with-icon" type="email" autoComplete="email" placeholder="you@example.com" {...form.register("email")} />
          </span>
        </Field>
        <PasswordField id="login-password" label="Password" value={form.watch("password")} onChange={(value) => form.setValue("password", value)} error={form.formState.errors.password?.message} autoComplete="current-password" />
        <Button type="submit" className="auth-v3-submit" disabled={form.formState.isSubmitting}>{form.formState.isSubmitting ? "Signing in…" : "Sign in"}</Button>
      </form>
      {process.env.NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED === "true" && <a className="auth-v3-submit" href="/api/auth/google/start">Continue with Google</a>}
      {serverError && <p className="auth-v3-server-error" role="alert">{serverError}</p>}
      {process.env.NEXT_PUBLIC_EMAIL_AUTH_ENABLED === "true" && <p className="auth-v3-form-switch">Forgot your password? <Link href="/forgot-password">Recover access</Link></p>}
      <p className="auth-v3-form-switch">New to CV Analyzer? <Link href="/register">Create an account</Link></p>
      <p className="auth-v3-privacy-line"><ShieldCheck aria-hidden="true" /> Session tokens remain in HttpOnly cookies.</p>
    </div>
  );
}

export function RegistrationForm({ role }: { role: "candidate" | "employer" }) {
  const { register: registerAccount } = useAuth();
  const router = useRouter();
  const [serverError, setServerError] = useState("");
  const form = useForm<FormValues>({ defaultValues: { email: "", password: "", confirmation: "", display_name: "", organization_name: "" } });
  const submit = form.handleSubmit(async (values) => {
    setServerError("");
    const parsed = registerSchema.safeParse(values);
    if (!parsed.success) { parsed.error.issues.forEach((issue) => form.setError(issue.path[0] as keyof FormValues, { message: issue.message })); return; }
    const input: RegisterInput = { email: parsed.data.email, password: parsed.data.password, role, ...(role === "candidate" ? { display_name: parsed.data.display_name || undefined } : { organization_name: parsed.data.organization_name || undefined }) };
    try {
      const result = await registerAccount(input);
      router.push("verification_required" in result ? "/verify-email?status=pending" : `/${role}`);
    }
    catch (error) { setServerError(error instanceof AuthClientError ? error.message : "The backend is unavailable. Try again shortly."); }
  });
  const isCandidate = role === "candidate";

  return (
    <div className="auth-v3-form">
      <FormHeader icon={<ShieldCheck aria-hidden="true" />} kicker={isCandidate ? "Candidate workspace" : "Employer workspace"} title={isCandidate ? "Create your candidate account" : "Create an employer account"} description={isCandidate ? "Organize resume evidence and career signals." : "Prepare a workspace for authorized candidate review."} />
      <form className="auth-v3-form-fields" onSubmit={submit} noValidate>
        <Field id="register-email" label="Email" error={form.formState.errors.email?.message}>
          <span className="auth-v3-input-wrap">
            <Mail className="auth-v3-input-icon" aria-hidden="true" />
            <Input id="register-email" className="auth-v3-input auth-v3-input-with-icon" type="email" autoComplete="email" placeholder="you@example.com" {...form.register("email")} />
          </span>
        </Field>
        {isCandidate ? <Field id="display-name" label="Display name (optional)" error={form.formState.errors.display_name?.message}><Input id="display-name" className="auth-v3-input" autoComplete="name" placeholder="Your name" {...form.register("display_name")} /></Field> : <Field id="organization-name" label="Organization name (optional)" error={form.formState.errors.organization_name?.message}><Input id="organization-name" className="auth-v3-input" autoComplete="organization" placeholder="Your organization" {...form.register("organization_name")} /></Field>}
        <PasswordField id="register-password" label="Password" value={form.watch("password")} onChange={(value) => form.setValue("password", value)} error={form.formState.errors.password?.message} placeholder="12+ characters" autoComplete="new-password" />
        <PasswordField id="register-confirmation" label="Confirm password" value={form.watch("confirmation") ?? ""} onChange={(value) => form.setValue("confirmation", value)} error={form.formState.errors.confirmation?.message} placeholder="Repeat your password" autoComplete="new-password" />
        <p className="auth-v3-password-help">{passwordMessage}</p>
        <Button type="submit" className="auth-v3-submit" disabled={form.formState.isSubmitting}>{form.formState.isSubmitting ? "Creating account…" : "Create account"}</Button>
      </form>
      {role === "candidate" && process.env.NEXT_PUBLIC_GOOGLE_OAUTH_ENABLED === "true" && <a className="auth-v3-submit" href="/api/auth/google/start">Continue with Google</a>}
      {serverError && <p className="auth-v3-server-error" role="alert">{serverError}</p>}
      <p className="auth-v3-form-switch">Already registered? <Link href="/login">Sign in</Link></p>
      <p className="auth-v3-privacy-line"><ShieldCheck aria-hidden="true" /> Session tokens remain in HttpOnly cookies.</p>
    </div>
  );
}
