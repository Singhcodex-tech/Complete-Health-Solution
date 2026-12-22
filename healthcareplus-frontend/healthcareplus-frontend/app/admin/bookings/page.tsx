"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Loader2, LogIn, ShieldAlert, Phone, Siren, Search, RefreshCw } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { api, ApiError, type Booking, type BookingStatus } from "@/lib/api";
import { services } from "@/lib/data";
import SectionHeading from "@/components/SectionHeading";
import { PaymentStatusBadge } from "@/components/payments/PaymentBadge";

const STATUSES: BookingStatus[] = ["pending", "confirmed", "in_progress", "completed", "cancelled"];

const STATUS_LABEL: Record<BookingStatus, string> = {
  pending: "Pending",
  confirmed: "Confirmed",
  in_progress: "In progress",
  completed: "Completed",
  cancelled: "Cancelled",
};

const STATUS_COLOR: Record<BookingStatus, string> = {
  pending: "text-amber-700 bg-amber-50 border-amber-300",
  confirmed: "text-primary bg-primary-soft border-primary/30",
  in_progress: "text-primary bg-primary-soft border-primary/30",
  completed: "text-accent bg-accent-soft border-accent/30",
  cancelled: "text-emergency bg-emergency-soft border-emergency/30",
};

function serviceName(slug: string) {
  const found = services.find((s) => s.slug === slug);
  if (found) return found.name;
  return slug.replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function AdminBookingsPage() {
  const { user, token, loading: authLoading } = useAuth();
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<BookingStatus | "all">("all");
  const [query, setQuery] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      setBookings(await api.bookings.all(token));
      setError(null);
    } catch {
      setError("Couldn't load bookings from the backend.");
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    load();
    // New bookings appear on their own while this tab is open.
    const timer = setInterval(() => {
      if (document.visibilityState === "visible") load();
    }, 30000);
    return () => clearInterval(timer);
  }, [load]);

  const changeStatus = async (id: string, status: BookingStatus) => {
    if (!token) return;
    setBusyId(id);
    try {
      const updated = await api.bookings.updateStatus(token, id, status);
      setBookings((prev) => prev.map((b) => (b.id === id ? { ...b, ...updated } : b)));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't update that booking.");
    } finally {
      setBusyId(null);
    }
  };

  const counts = useMemo(() => {
    const c: Record<string, number> = { all: bookings.length };
    for (const s of STATUSES) c[s] = bookings.filter((b) => b.status === s).length;
    return c;
  }, [bookings]);

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    return bookings
      .filter((b) => filter === "all" || b.status === filter)
      .filter(
        (b) =>
          !q ||
          (b.patient_name ?? "").toLowerCase().includes(q) ||
          (b.patient_phone ?? "").includes(q) ||
          (b.patient_email ?? "").toLowerCase().includes(q) ||
          serviceName(b.service_slug).toLowerCase().includes(q)
      )
      .sort((a, b) => {
        // Open emergencies first, then newest.
        const openA = a.is_emergency && a.status === "pending" ? 1 : 0;
        const openB = b.is_emergency && b.status === "pending" ? 1 : 0;
        if (openA !== openB) return openB - openA;
        return b.created_at.localeCompare(a.created_at);
      });
  }, [bookings, filter, query]);

  if (authLoading || loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-primary" />
      </div>
    );
  }

  if (!user) {
    return (
      <Guard
        icon={LogIn}
        title="Log in required"
        message="This dashboard is restricted to admin accounts."
        cta={{ href: "/login?next=/admin/bookings", label: "Log In" }}
      />
    );
  }

  if (user.role !== "admin") {
    return (
      <Guard
        icon={ShieldAlert}
        title="Admins only"
        message={`Your account (${user.email}) is signed in as a ${user.role}, which doesn't have access to this dashboard.`}
      />
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-5 py-14 md:px-8">
      <SectionHeading
        eyebrow="Admin dashboard"
        title="Service bookings"
        description="Nursing, ambulance, equipment, consultations and every other service request, with patient contact details."
      />

      {error && (
        <p className="mt-4 rounded-xl border border-emergency/30 bg-emergency-soft px-4 py-2.5 text-[13px] text-emergency">
          {error}
        </p>
      )}

      <div className="mt-8 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5">
          {(["all", ...STATUSES] as const).map((s) => (
            <button
              key={s}
              onClick={() => setFilter(s)}
              className={`rounded-full border px-3 py-1.5 text-[12.5px] font-medium transition-colors ${
                filter === s
                  ? "border-primary bg-primary-soft text-primary"
                  : "border-line text-ink-soft hover:border-primary/40"
              }`}
            >
              {s === "all" ? "All" : STATUS_LABEL[s]} · {counts[s] ?? 0}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-soft" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search name, phone, service"
              className="w-60 rounded-full border border-line bg-paper-raised py-2 pl-8 pr-3 text-[13px] text-ink outline-none focus:border-primary"
            />
          </div>
          <button
            onClick={load}
            className="flex h-9 w-9 items-center justify-center rounded-full border border-line text-ink-soft hover:border-primary/40"
            aria-label="Refresh"
          >
            <RefreshCw className="h-4 w-4" />
          </button>
        </div>
      </div>

      {visible.length === 0 ? (
        <p className="mt-6 text-[13.5px] text-ink-soft">No bookings match this view.</p>
      ) : (
        <div className="mt-5 overflow-x-auto rounded-xl border border-line">
          <table className="w-full border-collapse text-left text-[13px]">
            <thead>
              <tr className="border-b border-line bg-paper">
                <th className="px-4 py-2.5 font-medium text-ink-soft">Service</th>
                <th className="px-4 py-2.5 font-medium text-ink-soft">Patient</th>
                <th className="px-4 py-2.5 font-medium text-ink-soft">When</th>
                <th className="px-4 py-2.5 font-medium text-ink-soft">Payment</th>
                <th className="px-4 py-2.5 font-medium text-ink-soft">Status</th>
              </tr>
            </thead>
            <tbody>
              {visible.map((b) => (
                <tr key={b.id} className="border-b border-line align-top last:border-0">
                  <td className="px-4 py-3">
                    <p className="font-semibold text-ink">{serviceName(b.service_slug)}</p>
                    {b.is_emergency && (
                      <span className="mt-1 inline-flex items-center gap-1 rounded-full border border-emergency/30 bg-emergency-soft px-2 py-0.5 text-[11px] font-semibold text-emergency">
                        <Siren className="h-3 w-3" /> Emergency
                      </span>
                    )}
                    {b.doctor_name && (
                      <p className="mt-1 text-[12px] text-ink-soft">Doctor: {b.doctor_name}</p>
                    )}
                    {b.notes && (
                      <p className="mt-1 max-w-[260px] text-[12px] leading-snug text-ink-soft">Note: {b.notes}</p>
                    )}
                    <p className="mt-1 font-mono-tight text-[11px] text-ink-soft/70">#{b.id.slice(0, 8)}</p>
                  </td>
                  <td className="px-4 py-3">
                    <p className="font-medium text-ink">{b.patient_name ?? "—"}</p>
                    {b.patient_phone && (
                      <a
                        href={`tel:${b.patient_phone}`}
                        className="mt-0.5 inline-flex items-center gap-1 text-[12.5px] text-primary hover:underline"
                      >
                        <Phone className="h-3 w-3" /> {b.patient_phone}
                      </a>
                    )}
                    {b.patient_email && <p className="text-[12px] text-ink-soft">{b.patient_email}</p>}
                  </td>
                  <td className="px-4 py-3 text-ink-soft">
                    {b.preferred_date}
                    <br />
                    {b.preferred_time.slice(0, 5)}
                  </td>
                  <td className="px-4 py-3">
                    {b.payment ? (
                      <PaymentStatusBadge method={b.payment.method} status={b.payment.status} />
                    ) : (
                      <span className="text-ink-soft/60">Quote / free</span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-block rounded-full border px-2.5 py-1 text-[11.5px] font-semibold ${STATUS_COLOR[b.status]}`}
                    >
                      {STATUS_LABEL[b.status]}
                    </span>
                    <select
                      value={b.status}
                      disabled={busyId === b.id}
                      onChange={(e) => changeStatus(b.id, e.target.value as BookingStatus)}
                      className="mt-2 block rounded-lg border border-line bg-paper-raised px-2 py-1 text-[12.5px] text-ink disabled:opacity-60"
                      aria-label="Change status"
                    >
                      {STATUSES.map((s) => (
                        <option key={s} value={s}>
                          {STATUS_LABEL[s]}
                        </option>
                      ))}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function Guard({
  icon: Icon,
  title,
  message,
  cta,
}: {
  icon: typeof LogIn;
  title: string;
  message: string;
  cta?: { href: string; label: string };
}) {
  return (
    <div className="mx-auto flex min-h-[60vh] max-w-md flex-col items-center justify-center px-5 text-center">
      <Icon className="h-8 w-8 text-primary" />
      <h2 className="mt-4 font-display text-xl font-semibold text-ink">{title}</h2>
      <p className="mt-2 text-[14px] text-ink-soft">{message}</p>
      {cta && (
        <Link
          href={cta.href}
          className="mt-5 rounded-full bg-primary px-6 py-2.5 text-[14px] font-semibold text-white hover:bg-primary-dark"
        >
          {cta.label}
        </Link>
      )}
    </div>
  );
}
