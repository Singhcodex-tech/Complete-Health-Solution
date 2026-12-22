"use client";

import { useCallback, useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import Logo from "@/components/Logo";

const SHOW_MS = 4200;
const FADE_MS = 600;

/**
 * Welcome screen: logo + the Sanskrit shloka. Shown each time the site is opened
 * (a full page load that lands on the home page). Moving around the site afterwards,
 * or returning to Home through a link, does not show it again.
 */
export default function WelcomeSplash() {
  const pathname = usePathname();
  // Decided once, on the very first render of this page load.
  const [phase, setPhase] = useState<"show" | "leaving" | "gone">(pathname === "/" ? "show" : "gone");

  const dismiss = useCallback(() => {
    setPhase((p) => (p === "show" ? "leaving" : p));
  }, []);

  useEffect(() => {
    if (phase !== "show") return;
    const timer = setTimeout(dismiss, SHOW_MS);
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" || e.key === "Enter") dismiss();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("keydown", onKey);
    };
  }, [phase, dismiss]);

  useEffect(() => {
    if (phase !== "leaving") return;
    const t = setTimeout(() => setPhase("gone"), FADE_MS);
    return () => clearTimeout(t);
  }, [phase]);

  // Don't let the page scroll behind the welcome screen.
  useEffect(() => {
    if (phase === "gone") return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prev;
    };
  }, [phase]);

  if (phase === "gone") return null;

  return (
    <div
      className={`genki-splash fixed inset-0 z-[100] flex cursor-pointer flex-col items-center justify-center bg-paper px-6 text-center transition-opacity ${
        phase === "leaving" ? "opacity-0" : "opacity-100"
      }`}
      style={{ transitionDuration: `${FADE_MS}ms` }}
      onClick={dismiss}
      role="region"
      aria-label="Welcome to Genki Services"
    >
      <div className="genki-rise" style={{ animationDelay: "0ms" }}>
        <Logo size="xl" priority />
      </div>

      <p
        lang="sa"
        className="genki-rise mt-10 font-deva text-[34px] font-semibold leading-snug text-primary sm:text-[48px]"
        style={{ animationDelay: "450ms" }}
      >
        स्वास्थ्यं सर्वार्थसाधनम्
      </p>
      <p
        className="genki-rise mt-3 text-[15px] italic tracking-wide text-ink-soft sm:text-[17px]"
        style={{ animationDelay: "800ms" }}
      >
        Svāsthyaṃ sarvārthasādhanam
      </p>
      <p
        className="genki-rise mt-2 text-[14px] text-ink-soft sm:text-[16px]"
        style={{ animationDelay: "1100ms" }}
      >
        Health is the means to every goal.
      </p>

      <p
        className="genki-rise absolute bottom-8 text-[12.5px] text-ink-soft/70"
        style={{ animationDelay: "1600ms" }}
      >
        Tap anywhere to continue
      </p>
    </div>
  );
}
