"use client";

import { Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";

export function ThemeToggle() {
  const { resolvedTheme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);

  useEffect(() => setMounted(true), []);

  // next-themes resolves localStorage/system preferences only in the browser.
  // Keep the server render and the first client render deterministic, then
  // reveal the real control after the provider has resolved the preference.
  if (!mounted) {
    return (
      <Button variant="ghost" size="icon" aria-label="Theme preference loading" aria-busy="true" disabled>
        <Moon className="h-4 w-4" aria-hidden="true" />
      </Button>
    );
  }

  const dark = resolvedTheme === "dark";
  return (
    <Button variant="ghost" size="icon" aria-label={dark ? "Use light theme" : "Use dark theme"} onClick={() => setTheme(dark ? "light" : "dark")}>
      {dark ? <Sun className="h-4 w-4" aria-hidden="true" /> : <Moon className="h-4 w-4" aria-hidden="true" />}
    </Button>
  );
}
