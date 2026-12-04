"use client";

import { Suspense, useState, FormEvent } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { Mail, Lock, KeyRound, ShieldCheck, ArrowRight, CheckCircle2 } from "lucide-react";
import { api, ApiError } from "@/lib/api";

const inputClass =
  "w-full rounded-xl border border-line bg-paper-raised py-3 pl-10 pr-4 text-[14.5px] text-ink outline-none transition-colors focus:border-primary";
const buttonClass =
  "flex w-full items-center justify-center gap-2 rounded-full bg-primary py-3.5 text-[14.5px] font-semibold text-white transition-colors hover:bg-primary-dark disabled:opacity-60";

function ForgotPasswordForm() {
  const router = useRouter();
  const params = useSearchParams();

  const [step, setStep] = useState<"email" | "reset" | "done">("email");
  const [email, setEmail] = useState(params.get("email") || "");
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fail = (err: unknown) =>
    setError(err instanceof ApiError ? err.message : "Couldn't reach the server. Please try again.");

  const sendCode = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await api.auth.forgotPassword({ email });
      setStep("reset");
    } catch (err) {
      fail(err);
    } finally {
      setLoading(false);
    }
  };

  const reset = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password !== confirm) {
      setError("The two passwords don't match.");
      return;
    }
    setLoading(true);
    try {
      await api.auth.resetPassword({ email, code, new_password: password });
      setStep("done");
      setTimeout(() => router.push("/login"), 2500);
    } catch (err) {
      fail(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-[calc(100vh-5rem)] items-center justify-center px-5 py-14">
      <div className="w-full max-w-sm">
        <div className="mb-8 flex flex-col items-center text-center">
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-primary-soft">
            <KeyRound className="h-6 w-6 text-primary" />
          </div>
          <h1 className="mt-5 font-display text-2xl font-semibold text-ink">Reset your password</h1>
          <p className="mt-1.5 text-[13.5px] text-ink-soft">
            {step === "email" && "Enter your account email. We'll text a code to the phone number on the account."}
            {step === "reset" && "Enter the 6-digit code we texted you and choose a new password."}
            {step === "done" && "All set."}
          </p>
        </div>

        {step === "email" && (
          <form onSubmit={sendCode} className="space-y-4">
            <div className="relative">
              <Mail className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-soft" />
              <input
                required
                type="email"
                placeholder="Email address"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className={inputClass}
              />
            </div>
            {error && <ErrorBox message={error} />}
            <button type="submit" disabled={loading} className={buttonClass}>
              {loading ? "Sending…" : "Send code"}
              {!loading && <ArrowRight className="h-4 w-4" />}
            </button>
          </form>
        )}

        {step === "reset" && (
          <form onSubmit={reset} className="space-y-4">
            <div className="flex items-center gap-2 rounded-xl border border-accent/30 bg-accent-soft px-4 py-3 text-[13px] text-accent">
              <ShieldCheck className="h-4 w-4 shrink-0" />
              If that email has an account, a code is on its way.
            </div>
            <div className="relative">
              <KeyRound className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-soft" />
              <input
                required
                inputMode="numeric"
                autoFocus
                placeholder="6-digit code"
                value={code}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                className={`${inputClass} tracking-[0.3em]`}
              />
            </div>
            <div className="relative">
              <Lock className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-soft" />
              <input
                required
                type="password"
                minLength={8}
                pattern="(?=.*[A-Za-z])(?=.*\d).{8,}"
                title="At least 8 characters, with a letter and a number"
                placeholder="New password (8+ chars, letter & number)"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className={inputClass}
              />
            </div>
            <div className="relative">
              <Lock className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-soft" />
              <input
                required
                type="password"
                placeholder="Confirm new password"
                value={confirm}
                onChange={(e) => setConfirm(e.target.value)}
                className={inputClass}
              />
            </div>
            {error && <ErrorBox message={error} />}
            <button type="submit" disabled={loading || code.length < 4} className={buttonClass}>
              {loading ? "Updating…" : "Update password"}
              {!loading && <ArrowRight className="h-4 w-4" />}
            </button>
            <button
              type="button"
              onClick={() => {
                setStep("email");
                setCode("");
                setError(null);
              }}
              className="w-full text-center text-[13px] font-medium text-ink-soft hover:text-primary"
            >
              ← Use a different email
            </button>
          </form>
        )}

        {step === "done" && (
          <div className="flex flex-col items-center gap-3 rounded-2xl border border-accent/30 bg-accent-soft px-5 py-8 text-center">
            <CheckCircle2 className="h-8 w-8 text-accent" />
            <p className="text-[14.5px] font-medium text-ink">Password updated.</p>
            <p className="text-[13px] text-ink-soft">Taking you to the login page…</p>
          </div>
        )}

        <p className="mt-6 text-center text-[12.5px] text-ink-soft">
          <Link href="/login" className="hover:text-primary">
            ← Back to log in
          </Link>
        </p>
      </div>
    </div>
  );
}

function ErrorBox({ message }: { message: string }) {
  return (
    <div className="rounded-xl border border-emergency/30 bg-emergency-soft px-4 py-3 text-[13px] text-emergency">
      {message}
    </div>
  );
}

export default function ForgotPasswordPage() {
  return (
    <Suspense fallback={null}>
      <ForgotPasswordForm />
    </Suspense>
  );
}
