"use client";

import { useEffect, useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { Check, Eye, EyeOff, LockKeyhole, LogOut, MapPin, ShieldCheck, UserRound } from "lucide-react";
import { useTheme } from "next-themes";
import { useAuth } from "@/providers/auth-provider";
import { AuthClientError } from "@/lib/auth/client";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { StatusNotice } from "@/components/ui/status-notice";
import { Tabs } from "@/components/ui/tabs";
import { cn } from "@/lib/utils";

const passwordSchema = z.object({ current: z.string().min(1, "Enter your current password."), next: z.string().min(12, "Use at least 12 characters.").regex(/[A-Z]/, "Include an uppercase letter.").regex(/[a-z]/, "Include a lowercase letter.").regex(/[0-9]/, "Include a number."), confirmation: z.string().min(1, "Confirm your new password.") }).refine((data) => data.next === data.confirmation, { path: ["confirmation"], message: "Passwords must match." });
type PasswordValues = { current: string; next: string; confirmation: string };
type ProfileValues = { display_name: string; location: string; organization_name: string };

function initials(name: string) {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  return (parts.slice(0, 2).map((part) => part[0]).join("") || "CV").toUpperCase();
}

function FieldError({ children }: { children?: string }) { return children ? <span className="text-xs text-danger">{children}</span> : null; }

export function AccountSettings() {
  const { user, changePassword, updateProfile, logout } = useAuth();
  const { theme, resolvedTheme, setTheme } = useTheme();
  const [activeTab, setActiveTab] = useState("profile");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [confirmLogout, setConfirmLogout] = useState(false);
  const [showCurrent, setShowCurrent] = useState(false);
  const [showNext, setShowNext] = useState(false);
  const [showConfirmation, setShowConfirmation] = useState(false);
  const passwordForm = useForm<PasswordValues>({ defaultValues: { current: "", next: "", confirmation: "" } });
  const profileForm = useForm<ProfileValues>({ defaultValues: { display_name: "", location: "", organization_name: "" } });

  useEffect(() => {
    profileForm.reset({ display_name: user?.display_name ?? "", location: user?.location ?? "", organization_name: user?.organization_name ?? "" });
  }, [profileForm, user?.display_name, user?.location, user?.organization_name]);

  const profileName = user?.display_name || user?.organization_name || user?.email?.split("@")[0] || "Account";
  const roleLabel = user?.role === "administrator" ? "Administrator" : user?.role === "employer" ? "Employer" : "Candidate";
  const passwordValue = passwordForm.watch("next", "");
  const passwordChecks = useMemo(() => [passwordValue.length >= 12, /[A-Z]/.test(passwordValue), /[a-z]/.test(passwordValue), /[0-9]/.test(passwordValue)], [passwordValue]);

  const clearNotice = () => { setMessage(""); setError(""); };
  const submitProfile = profileForm.handleSubmit(async (values) => {
    clearNotice();
    try {
      await updateProfile({ display_name: values.display_name || undefined, location: values.location || undefined, organization_name: values.organization_name || undefined });
      setMessage("Your profile changes are saved.");
    } catch (reason) { setError(reason instanceof AuthClientError ? reason.message : "Unable to save your profile right now."); }
  });
  const submitPassword = passwordForm.handleSubmit(async (values) => {
    clearNotice();
    const parsed = passwordSchema.safeParse(values);
    if (!parsed.success) { parsed.error.issues.forEach((issue) => passwordForm.setError(issue.path[0] as keyof PasswordValues, { message: issue.message })); return; }
    try { await changePassword(parsed.data.current, parsed.data.next); }
    catch (reason) { setError(reason instanceof AuthClientError ? reason.message : "Unable to change your password right now."); }
  });

  return <div className={cn("mx-auto max-w-4xl space-y-6", user?.role === "employer" && "employer-v3-settings", user?.role === "administrator" && "admin-v3-settings")}>
    <section className="relative overflow-hidden rounded-2xl border bg-card p-6 shadow-sm sm:p-8">
      <div className="absolute inset-x-0 top-0 h-1 bg-primary" aria-hidden="true" />
      <div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-4"><div className="grid h-16 w-16 shrink-0 place-items-center rounded-2xl bg-primary text-xl font-semibold text-primary-foreground">{initials(profileName)}</div><div><p className="text-sm text-muted-foreground">Account settings</p><h1 className="mt-1 text-2xl font-semibold tracking-tight sm:text-3xl">{profileName}</h1><div className="mt-2 flex flex-wrap items-center gap-2 text-sm text-muted-foreground"><span>{roleLabel}</span><span aria-hidden="true">·</span><span className="inline-flex items-center gap-1 text-success"><span className="h-1.5 w-1.5 rounded-full bg-current" />{user?.status ?? "Unknown"}</span></div></div></div>
        <div className="rounded-xl border bg-background/60 px-4 py-3 text-sm"><p className="text-xs uppercase tracking-[0.14em] text-muted-foreground">Signed in as</p><p className="mt-1 max-w-[18rem] truncate font-medium">{user?.email}</p></div>
      </div>
    </section>
    <Tabs tabs={[{ id: "profile", label: "Profile" }, { id: "security", label: "Security" }, { id: "preferences", label: "Preferences" }]} active={activeTab} onChange={(id) => { clearNotice(); setActiveTab(id); }} />
    {message && <StatusNotice title="Saved"><span>{message}</span></StatusNotice>}
    {error && <StatusNotice title="Couldn’t save changes" review><span>{error}</span></StatusNotice>}
    {activeTab === "profile" && <Card><CardHeader><CardTitle className="flex items-center gap-2"><UserRound className="h-5 w-5 text-primary" />Profile information</CardTitle><p className="text-sm text-muted-foreground">Keep the details employers and collaborators see up to date.</p></CardHeader><CardContent><form className="grid gap-5 sm:grid-cols-2" onSubmit={submitProfile} noValidate>
      <label className="space-y-2 text-sm font-medium">Email address<Input value={user?.email ?? ""} readOnly aria-readonly="true" className="mt-1 bg-muted/40" /></label>
      <label className="space-y-2 text-sm font-medium">Account role<Input value={roleLabel} readOnly aria-readonly="true" className="mt-1 bg-muted/40 capitalize" /></label>
      {user?.role === "candidate" && <><label className="space-y-2 text-sm font-medium">Display name<Input maxLength={200} autoComplete="name" className="mt-1" {...profileForm.register("display_name")} /></label><label className="space-y-2 text-sm font-medium"><span className="inline-flex items-center gap-1">Location <MapPin className="h-3.5 w-3.5 text-muted-foreground" /></span><Input maxLength={200} autoComplete="address-level2" className="mt-1" {...profileForm.register("location")} /></label></>}
      {user?.role === "employer" && <label className="space-y-2 text-sm font-medium sm:col-span-2">Organization name<Input maxLength={255} autoComplete="organization" className="mt-1" {...profileForm.register("organization_name")} /></label>}
      {user?.role === "administrator" && <p className="sm:col-span-2 text-sm text-muted-foreground">Administrator profile fields are intentionally limited. Account role and status are managed through protected operations.</p>}
      <div className="flex items-center gap-3 sm:col-span-2"><Button disabled={profileForm.formState.isSubmitting || !profileForm.formState.isDirty}>{profileForm.formState.isSubmitting ? "Saving…" : "Save changes"}</Button>{profileForm.formState.isDirty && <span className="text-xs text-warning">Unsaved changes</span>}</div>
    </form></CardContent></Card>}
    {activeTab === "security" && <div className="space-y-5"><Card><CardHeader><CardTitle className="flex items-center gap-2"><LockKeyhole className="h-5 w-5 text-primary" />Password</CardTitle><p className="text-sm text-muted-foreground">Use a strong password. Changing it signs out all active sessions.</p></CardHeader><CardContent><form className="max-w-xl space-y-4" onSubmit={submitPassword} noValidate>
      {[{ id: "current", label: "Current password", auto: "current-password", show: showCurrent, toggle: () => setShowCurrent(!showCurrent) }, { id: "next", label: "New password", auto: "new-password", show: showNext, toggle: () => setShowNext(!showNext) }, { id: "confirmation", label: "Confirm new password", auto: "new-password", show: showConfirmation, toggle: () => setShowConfirmation(!showConfirmation) }].map((field) => <label key={field.id} className="block space-y-2 text-sm font-medium">{field.label}<span className="relative block"><Input type={field.show ? "text" : "password"} autoComplete={field.auto} className="pr-11" {...passwordForm.register(field.id as keyof PasswordValues)} /><button type="button" className="absolute inset-y-0 right-0 grid w-11 place-items-center text-muted-foreground hover:text-foreground" onClick={field.toggle} aria-label={field.show ? `Hide ${field.label.toLowerCase()}` : `Show ${field.label.toLowerCase()}`}>{field.show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}</button></span><FieldError>{passwordForm.formState.errors[field.id as keyof PasswordValues]?.message}</FieldError></label>)}
      <div className="rounded-xl border bg-muted/30 p-4"><p className="text-sm font-medium">Password strength</p><div className="mt-3 grid gap-2 sm:grid-cols-2">{["12+ characters", "One uppercase letter", "One lowercase letter", "One number"].map((label, index) => <span key={label} className={cn("inline-flex items-center gap-2 text-xs", passwordChecks[index] ? "text-success" : "text-muted-foreground")}><Check className="h-3.5 w-3.5" />{label}</span>)}</div></div><Button disabled={passwordForm.formState.isSubmitting}>{passwordForm.formState.isSubmitting ? "Updating…" : "Change password"}</Button>
    </form></CardContent></Card><Card><CardHeader><CardTitle className="flex items-center gap-2"><ShieldCheck className="h-5 w-5 text-primary" />Active sessions</CardTitle></CardHeader><CardContent><p className="text-sm text-muted-foreground">Sign out everywhere if you suspect your account has been accessed elsewhere.</p>{confirmLogout ? <div className="mt-4 flex flex-wrap items-center gap-2"><p className="w-full text-sm font-medium">Sign out of every active session?</p><Button variant="danger" onClick={() => void logout(true)}>Sign out all sessions</Button><Button variant="ghost" onClick={() => setConfirmLogout(false)}>Cancel</Button></div> : <Button className="mt-4" variant="outline" onClick={() => setConfirmLogout(true)}><LogOut className="h-4 w-4" />Sign out all sessions</Button>}</CardContent></Card></div>}
    {activeTab === "preferences" && <Card><CardHeader><CardTitle>Preferences</CardTitle><p className="text-sm text-muted-foreground">Choose how the workspace looks on this device.</p></CardHeader><CardContent><div className="flex flex-col gap-4 rounded-xl border p-4 sm:flex-row sm:items-center sm:justify-between"><div><p className="font-medium">Appearance</p><p className="mt-1 text-sm text-muted-foreground">Use the theme that works best for your review sessions.</p></div><div className="flex gap-2" role="group" aria-label="Appearance preference">{["light", "dark", "system"].map((option) => <Button key={option} size="sm" variant={(theme === option || (!theme && option === resolvedTheme)) ? "default" : "outline"} onClick={() => setTheme(option)}>{option[0].toUpperCase() + option.slice(1)}</Button>)}</div></div></CardContent></Card>}
  </div>;
}
