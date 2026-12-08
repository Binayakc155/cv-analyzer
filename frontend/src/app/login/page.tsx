"use client";

import Link from "next/link";
import { ArrowLeft, LockKeyhole } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { StatusNotice } from "@/components/ui/status-notice";

export default function LoginPage() {
  return <main className="grid min-h-screen place-items-center px-4 py-12"><Card className="w-full max-w-md"><CardHeader><Link href="/" className="mb-4 inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"><ArrowLeft className="h-4 w-4" />Back to home</Link><div className="mb-2 grid h-10 w-10 place-items-center rounded-lg bg-primary/10 text-primary"><LockKeyhole className="h-5 w-5" /></div><CardTitle className="text-xl">Sign in to CV Analyzer</CardTitle><p className="text-sm text-muted-foreground">Authentication integration is prepared for Phase 13B.</p></CardHeader><CardContent><form className="space-y-4" onSubmit={(event) => event.preventDefault()}><label className="block space-y-2 text-sm font-medium">Email<Input type="email" placeholder="you@example.com" disabled /></label><label className="block space-y-2 text-sm font-medium">Password<Input type="password" placeholder="••••••••" disabled /></label><Button className="w-full" disabled>Sign in (Phase 13B)</Button></form><div className="mt-5"><StatusNotice title="No credentials are stored here">The foundation does not persist access or refresh tokens in localStorage.</StatusNotice></div></CardContent></Card></main>;
}
