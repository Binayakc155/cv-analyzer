"use client";

import Link from "next/link";
import { Menu, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { ThemeToggle } from "@/components/layout/theme-toggle";

const navigation = [
  ["Product", "#platform"],
  ["Features", "#features"],
  ["Candidates", "#candidate-experience"],
  ["Employers", "#employer-experience"],
  ["Technology", "#technology"],
] as const;

export function LandingNav() {
  const [isOpen, setIsOpen] = useState(false);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const navigationRef = useRef<HTMLElement>(null);

  useEffect(() => {
    if (!isOpen) return;

    const focusable = () => Array.from(navigationRef.current?.querySelectorAll<HTMLElement>("a, button") ?? []);
    focusable()[0]?.focus();

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setIsOpen(false);
        requestAnimationFrame(() => triggerRef.current?.focus());
        return;
      }
      if (event.key !== "Tab") return;
      const items = focusable();
      if (items.length === 0) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.body.style.overflow = "";
    };
  }, [isOpen]);

  const closeMenu = () => {
    setIsOpen(false);
    requestAnimationFrame(() => triggerRef.current?.focus());
  };

  return (
    <>
      <a href="#main-content" className="landing-skip-link">Skip to content</a>
      <header className="landing-nav landing-v3-nav">
        <div className="landing-v3-nav-inner">
          <Link href="/" className="landing-v3-brand" aria-label="CV Analyzer home">
            <span className="landing-logo-mark">CV</span>
            <span>CV Analyzer</span>
          </Link>

          <nav className="landing-v3-desktop-nav" aria-label="Primary navigation">
            {navigation.map(([label, href]) => (
              <a key={href} href={href} className="landing-v3-nav-link">
                {label}
              </a>
            ))}
          </nav>

          <div className="landing-v3-nav-actions">
            <div className="landing-v3-theme-control"><ThemeToggle /></div>
            <Link href="/login" className="landing-v3-login">
              Sign in
            </Link>
            <Link href="/register" className="landing-v3-nav-cta">
              Get started
            </Link>
            <button
              ref={triggerRef}
              type="button"
              className="landing-v3-menu-button"
              aria-expanded={isOpen}
              aria-controls="public-navigation"
              aria-label={isOpen ? "Close navigation" : "Open navigation"}
              onClick={() => setIsOpen((open) => !open)}
            >
              {isOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        <nav
          ref={navigationRef}
          id="public-navigation"
          aria-label="Mobile navigation"
          className={isOpen ? "landing-mobile-navigation landing-v3-mobile-nav" : "hidden"}
        >
          <div className="landing-v3-mobile-nav-inner">
            {navigation.map(([label, href]) => (
              <a key={href} href={href} className="landing-v3-mobile-link" onClick={closeMenu}>
                {label}
              </a>
            ))}
            <div className="landing-v3-mobile-actions">
              <Link href="/login" className="landing-v3-mobile-secondary" onClick={closeMenu}>Sign in</Link>
              <Link href="/register" className="landing-v3-nav-cta" onClick={closeMenu}>Get started</Link>
            </div>
          </div>
        </nav>
      </header>
    </>
  );
}
