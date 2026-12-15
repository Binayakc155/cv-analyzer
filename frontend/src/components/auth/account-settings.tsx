"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { useAuth } from "@/providers/auth-provider";
import { AuthClientError } from "@/lib/auth/client";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { StatusNotice } from "@/components/ui/status-notice";
import { cn } from "@/lib/utils";

const passwordSchema = z.object({ current: z.string().min(1, "Enter your current password."), next: z.string().min(12, "Use at least 12 characters.").regex(/[A-Z]/, "Include an uppercase letter.").regex(/[a-z]/, "Include a lowercase letter.").regex(/[0-9]/, "Include a number."), confirmation: z.string().min(1, "Confirm your new password.") }).refine((data) => data.next === data.confirmation, { path: ["confirmation"], message: "Passwords must match." });

export function AccountSettings() {
  const { user, changePassword, updateProfile, logout } = useAuth();
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const passwordForm = useForm<{ current: string; next: string; confirmation: string }>();
  const profileForm = useForm<{ display_name: string; location: string; organization_name: string }>({ defaultValues: { display_name: "", location: "", organization_name: "" } });
  const submitProfile = profileForm.handleSubmit(async (values) => {
    setError(""); setMessage("");
    try { await updateProfile({ display_name: values.display_name || undefined, location: values.location || undefined, organization_name: values.organization_name || undefined }); setMessage("Profile details updated."); }
    catch (reason) { setError(reason instanceof AuthClientError ? reason.message : "Unable to update profile."); }
  });
  const submitPassword = passwordForm.handleSubmit(async (values) => {
    setError(""); setMessage(""); const parsed = passwordSchema.safeParse(values);
    if (!parsed.success) { parsed.error.issues.forEach((issue) => passwordForm.setError(issue.path[0] as "current" | "next" | "confirmation", { message: issue.message })); return; }
    try { await changePassword(parsed.data.current, parsed.data.next); } catch (reason) { setError(reason instanceof AuthClientError ? reason.message : "Unable to change password."); }
  });
  return <div className={cn("space-y-6", user?.role === "employer" && "employer-v3-settings", user?.role === "administrator" && "admin-v3-settings")}><div><p className="text-sm font-medium text-primary">Account</p><h1 className="mt-1 text-3xl font-semibold">Settings</h1><p className="mt-2 text-muted-foreground">Manage the supported parts of your account. Role and account status are controlled by the backend.</p></div><Card><CardHeader><CardTitle>Account information</CardTitle></CardHeader><CardContent className="grid gap-4 sm:grid-cols-3"><div><p className="text-xs uppercase tracking-wide text-muted-foreground">Email</p><p className="mt-1 text-sm font-medium">{user?.email}</p></div><div><p className="text-xs uppercase tracking-wide text-muted-foreground">Role</p><p className="mt-1 text-sm font-medium capitalize">{user?.role}</p></div><div><p className="text-xs uppercase tracking-wide text-muted-foreground">Status</p><p className="mt-1 text-sm font-medium capitalize">{user?.status}</p></div></CardContent></Card><Card><CardHeader><CardTitle>Profile details</CardTitle></CardHeader><CardContent><form className="max-w-lg space-y-4" onSubmit={submitProfile} noValidate>{user?.role === "candidate" ? <><label className="block space-y-2 text-sm font-medium">Display name<Input maxLength={200} autoComplete="name" {...profileForm.register("display_name")} /></label><label className="block space-y-2 text-sm font-medium">Location<Input maxLength={200} autoComplete="address-level2" {...profileForm.register("location")} /></label></> : user?.role === "employer" ? <label className="block space-y-2 text-sm font-medium">Organization name<Input maxLength={255} autoComplete="organization" {...profileForm.register("organization_name")} /></label> : <p className="text-sm text-muted-foreground">Administrator profile fields are intentionally limited in this interface.</p>}<Button disabled={profileForm.formState.isSubmitting}>{profileForm.formState.isSubmitting ? "Saving…" : "Save profile"}</Button></form>{error && <p className="mt-4 text-sm text-danger">{error}</p>}{message && <p className="mt-4 text-sm text-success">{message}</p>}</CardContent></Card><Card><CardHeader><CardTitle>Change password</CardTitle></CardHeader><CardContent><form className="max-w-lg space-y-4" onSubmit={submitPassword} noValidate><label className="block space-y-2 text-sm font-medium">Current password<Input type="password" autoComplete="current-password" {...passwordForm.register("current")} />{passwordForm.formState.errors.current && <span className="text-xs text-danger">{passwordForm.formState.errors.current.message}</span>}</label><label className="block space-y-2 text-sm font-medium">New password<Input type="password" autoComplete="new-password" {...passwordForm.register("next")} />{passwordForm.formState.errors.next && <span className="text-xs text-danger">{passwordForm.formState.errors.next.message}</span>}</label><label className="block space-y-2 text-sm font-medium">Confirm new password<Input type="password" autoComplete="new-password" {...passwordForm.register("confirmation")} />{passwordForm.formState.errors.confirmation && <span className="text-xs text-danger">{passwordForm.formState.errors.confirmation.message}</span>}</label><Button disabled={passwordForm.formState.isSubmitting}>{passwordForm.formState.isSubmitting ? "Updating…" : "Change password"}</Button></form><div className="mt-5"><StatusNotice title="Session safety">Changing your password revokes all refresh sessions. You will be asked to sign in again.</StatusNotice></div></CardContent></Card><Card><CardHeader><CardTitle>Session management</CardTitle></CardHeader><CardContent><p className="text-sm text-muted-foreground">Sign out of every active session on this account.</p><Button className="mt-4" variant="outline" onClick={() => void logout(true)}>Sign out all sessions</Button></CardContent></Card></div>;
}
