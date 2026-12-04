"use client";

import { useState, FormEvent } from "react";
import { ShieldCheck, Smartphone } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { api, ApiError } from "@/lib/api";

/** Shown to logged-in patients whose phone number isn't verified yet. */
export default function PhoneVerifyCard() {
  const { user, token, refreshUser } = useAuth();
  const [sent, setSent] = useState(false);
  const [code, setCode] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!user || !token || user.role !== "patient" || user.phone_verified) return null;

  const fail = (err: unknown) =>
    setError(err instanceof ApiError ? err.message : "Couldn't reach the server. Please try again.");

  const send = async () => {
    setError(null);
    setLoading(true);
    try {
      await api.auth.sendPhoneOtp(token);
      setSent(true);
    } catch (err) {
      fail(err);
    } finally {
      setLoading(false);
    }
  };

  const verify = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await api.auth.verifyPhone(token, code);
      await refreshUser(); // card disappears once phone_verified is true
    } catch (err) {
      fail(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="my-5 rounded-2xl border border-primary/25 bg-primary-soft p-4 sm:p-5">
      <div className="flex items-start gap-3">
        <Smartphone className="mt-0.5 h-5 w-5 shrink-0 text-primary" />
        <div className="min-w-0 flex-1">
          <p className="text-[14.5px] font-semibold text-ink">Verify your phone number</p>
          <p className="mt-0.5 text-[13px] text-ink-soft">
            We&apos;ll text a code to {user.phone}. It lets our team and riders reach you about your booking.
          </p>

          {!sent ? (
            <button
              type="button"
              onClick={send}
              disabled={loading}
              className="mt-3 rounded-full bg-primary px-5 py-2 text-[13.5px] font-semibold text-white hover:bg-primary-dark disabled:opacity-60"
            >
              {loading ? "Sending…" : "Send code"}
            </button>
          ) : (
            <form onSubmit={verify} className="mt-3 flex flex-wrap items-center gap-2">
              <input
                required
                inputMode="numeric"
                autoFocus
                placeholder="6-digit code"
                value={code}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                className="w-40 rounded-xl border border-line bg-paper-raised px-3.5 py-2 text-[14px] tracking-[0.25em] text-ink outline-none focus:border-primary"
              />
              <button
                type="submit"
                disabled={loading || code.length < 4}
                className="inline-flex items-center gap-1.5 rounded-full bg-primary px-5 py-2 text-[13.5px] font-semibold text-white hover:bg-primary-dark disabled:opacity-60"
              >
                <ShieldCheck className="h-4 w-4" />
                {loading ? "Verifying…" : "Verify"}
              </button>
              <button
                type="button"
                onClick={send}
                disabled={loading}
                className="text-[13px] font-medium text-primary hover:underline disabled:opacity-60"
              >
                Resend
              </button>
            </form>
          )}

          {error && <p className="mt-2 text-[13px] text-emergency">{error}</p>}
        </div>
      </div>
    </div>
  );
}
