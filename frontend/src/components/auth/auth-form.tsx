"use client";

import Link from "next/link";
import { Eye, EyeOff, LockKeyhole, Mail, ShieldCheck } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { useAuth } from "@/providers/auth-provider";
import { AuthClientError } from "@/lib/auth/client";
import type { RegisterInput } from "@/lib/auth/types";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { StatusNotice } from "@/components/ui/status-notice";

const passwordMessage = "Use at least 12 characters with uppercase, lowercase, and a number.";
const passwordSchema = z.string().min(12, passwordMessage).regex(/[A-Z]/, passwordMessage).regex(/[a-z]/, passwordMessage).regex(/[0-9]/, passwordMessage);
const loginSchema = z.object({ email: z.string().email("Enter a valid email address."), password: z.string().min(1, "Enter your password.") });
const registerSchema = z.object({ email: z.string().email("Enter a valid email address."), password: passwordSchema, confirmation: z.string().min(1, "Confirm your password."), display_name: z.string().max(200).optional(), organization_name: z.string().max(255).optional() }).refine((value) => value.password === value.confirmation, { path: ["confirmation"], message: "Passwords must match." });

type FormValues = { email: string; password: string; confirmation?: string; display_name?: string; organization_name?: string };

function Field({ label, error, children }: { label: string; error?: string; children: React.ReactNode }) {
  return <label className="block space-y-2 text-sm font-medium"><span>{label}</span>{children}{error && <span className="block text-xs font-normal text-danger" role="alert">{error}</span>}</label>;
}

function PasswordField({ label, value, onChange, error, placeholder }: { label: string; value: string; onChange: (value: string) => void; error?: string; placeholder?: string }) {
  const [visible, setVisible] = useState(false);
  return <Field label={label} error={error}><span className="relative block"><Input type={visible ? "text" : "password"} value={value} onChange={(event) => onChange(event.target.value)} placeholder={placeholder} autoComplete={label === "Password" ? "current-password" : "new-password"} className="pr-11" /><button type="button" className="absolute right-2 top-1/2 -translate-y-1/2 rounded p-1 text-muted-foreground hover:text-foreground" onClick={() => setVisible((current) => !current)} aria-label={visible ? "Hide password" : "Show password"}>{visible ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}</button></span></Field>;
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
  return <AuthCard icon={<LockKeyhole className="h-5 w-5" />} title="Welcome back" description="Sign in to review your evidence workspace."><form className="space-y-4" onSubmit={submit} noValidate><Field label="Email" error={form.formState.errors.email?.message}><span className="relative block"><Mail className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" /><Input className="pl-9" type="email" autoComplete="email" placeholder="you@example.com" {...form.register("email")} /></span></Field><PasswordField label="Password" value={form.watch("password")} onChange={(value) => form.setValue("password", value)} error={form.formState.errors.password?.message} /><Button className="w-full" disabled={form.formState.isSubmitting}>{form.formState.isSubmitting ? "Signing in…" : "Sign in"}</Button></form>{serverError && <p className="mt-4 text-sm text-danger" role="alert">{serverError}</p>}<p className="mt-6 text-center text-sm text-muted-foreground">New to CV Analyzer? <Link href="/register" className="font-medium text-primary hover:underline">Create an account</Link></p></AuthCard>;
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
    try { await registerAccount(input); router.push(`/${role}`); }
    catch (error) { setServerError(error instanceof AuthClientError ? error.message : "The backend is unavailable. Try again shortly."); }
  });
  return <AuthCard icon={<ShieldCheck className="h-5 w-5" />} title={role === "candidate" ? "Create your candidate account" : "Create an employer account"} description={role === "candidate" ? "Start organizing your resume evidence and career signals." : "Prepare a workspace for jobs and authorized candidate review."}><form className="space-y-4" onSubmit={submit} noValidate><Field label="Email" error={form.formState.errors.email?.message}><Input type="email" autoComplete="email" placeholder="you@example.com" {...form.register("email")} /></Field>{role === "candidate" ? <Field label="Display name (optional)" error={form.formState.errors.display_name?.message}><Input autoComplete="name" placeholder="Your name" {...form.register("display_name")} /></Field> : <Field label="Organization name" error={form.formState.errors.organization_name?.message}><Input autoComplete="organization" placeholder="Your organization" {...form.register("organization_name")} /></Field>}<PasswordField label="Password" value={form.watch("password")} onChange={(value) => form.setValue("password", value)} error={form.formState.errors.password?.message} placeholder="12+ characters" /><PasswordField label="Confirm password" value={form.watch("confirmation") ?? ""} onChange={(value) => form.setValue("confirmation", value)} error={form.formState.errors.confirmation?.message} placeholder="Repeat your password" /><p className="text-xs text-muted-foreground">{passwordMessage}</p><Button className="w-full" disabled={form.formState.isSubmitting}>{form.formState.isSubmitting ? "Creating account…" : "Create account"}</Button></form>{serverError && <p className="mt-4 text-sm text-danger" role="alert">{serverError}</p>}<p className="mt-6 text-center text-sm text-muted-foreground">Already registered? <Link href="/login" className="font-medium text-primary hover:underline">Sign in</Link></p></AuthCard>;
}

function AuthCard({ icon, title, description, children }: { icon: React.ReactNode; title: string; description: string; children: React.ReactNode }) {
  return <Card className="w-full max-w-md"><CardHeader><Link href="/" className="mb-4 text-sm text-muted-foreground hover:text-foreground">← Back to CV Analyzer</Link><div className="mb-2 grid h-10 w-10 place-items-center rounded-lg bg-primary/10 text-primary">{icon}</div><CardTitle className="text-xl">{title}</CardTitle><CardDescription>{description}</CardDescription></CardHeader><CardContent>{children}<div className="mt-5"><StatusNotice title="Privacy by design">Session tokens are kept in HttpOnly cookies and are never exposed to browser storage.</StatusNotice></div></CardContent></Card>;
}
