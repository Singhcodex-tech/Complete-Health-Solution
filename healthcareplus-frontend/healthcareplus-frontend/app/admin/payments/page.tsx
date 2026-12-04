"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AnimatePresence, motion } from "framer-motion";
import { Download, Loader2, LogIn, Search, ShieldAlert, X } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import {
  api,
  ApiError,
  type PaymentAdmin,
  type PaymentAdminDetail,
  type PaymentFilters,
  type PaymentList,
  type PaymentMethod,
  type PaymentStatus,
  type PaymentSummary,
} from "@/lib/api";
import { fmtDate, fmtDateTime, rupees } from "@/lib/format";
import SectionHeading from "@/components/SectionHeading";
import { PaymentMethodTag, PaymentStatusBadge } from "@/components/payments/PaymentBadge";

const PAGE_SIZE = 20;
const EVENT_LABEL: Record<string, string> = {
  created: "Payment created",
  online_started: "Online checkout opened",
  paid_online: "Paid online",
  online_failed: "Online payment failed",
  signature_mismatch: "Verification failed (bad signature)",
  method_changed: "Payment method changed",
  cod_collected: "Cash collected",
  refunded: "Refunded",
  amount_changed: "Amount changed",
};

export default function AdminPaymentsPage() {
  const { user, token, loading: authLoading } = useAuth();

  const [status, setStatus] = useState<PaymentStatus | "">("");
  const [method, setMethod] = useState<PaymentMethod | "">("");
  // Lets other pages deep-link here, e.g. /admin/payments?q=JVN-20261120-A1B2C3
  const initialQ = () =>
    typeof window === "undefined" ? "" : new URLSearchParams(window.location.search).get("q") ?? "";
  const [qInput, setQInput] = useState(initialQ);
  const [q, setQ] = useState(initialQ);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [page, setPage] = useState(1);

  const [list, setList] = useState<PaymentList | null>(null);
  const [summary, setSummary] = useState<PaymentSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);
  const [openId, setOpenId] = useState<string | null>(null);

  useEffect(() => {
    const t = setTimeout(() => {
      setQ(qInput.trim());
      setPage(1);
    }, 350);
    return () => clearTimeout(t);
  }, [qInput]);

  const filters: PaymentFilters = {
    status: status || undefined,
    method: method || undefined,
    q: q || undefined,
    date_from: dateFrom || undefined,
    date_to: dateTo || undefined,
  };
  const filterKey = JSON.stringify(filters);

  const load = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    try {
      const f: PaymentFilters = JSON.parse(filterKey);
      const [l, s] = await Promise.all([
        api.payments.adminList(token, { ...f, page, page_size: PAGE_SIZE }),
        api.payments.adminSummary(token, { date_from: f.date_from, date_to: f.date_to }),
      ]);
      setList(l);
      setSummary(s);
      setError(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't load payments. Is the backend running?");
    } finally {
      setLoading(false);
    }
  }, [token, filterKey, page]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- fetch whenever filters or page change
    void load();
  }, [load]);

  const exportCsv = async () => {
    if (!token) return;
    setExporting(true);
    try {
      await api.payments.exportCsv(token, filters);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Export failed.");
    } finally {
      setExporting(false);
    }
  };

  if (authLoading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-primary" />
      </div>
    );
  }
  if (!user) {
    return <Guard icon={LogIn} title="Log in required" message="Sign in with an admin account." cta={{ href: "/login?next=/admin/payments", label: "Log In" }} />;
  }
  if (user.role !== "admin") {
    return <Guard icon={ShieldAlert} title="Admins only" message="You don't have access to payment records." />;
  }

  const totalPages = list ? Math.max(1, Math.ceil(list.total / list.page_size)) : 1;
  const field = "rounded-xl border border-line bg-paper-raised px-3 py-2 text-[13.5px] text-ink outline-none focus:border-primary";

  return (
    <div className="mx-auto max-w-7xl px-5 py-12 md:px-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <SectionHeading eyebrow="Admin" title="Payments" description="Every payment, online or cash on delivery, with a full history." />
        <button
          onClick={exportCsv}
          disabled={exporting}
          className="inline-flex items-center gap-2 rounded-full border border-primary/30 bg-primary-soft px-5 py-2.5 text-[13.5px] font-semibold text-primary hover:bg-primary/10 disabled:opacity-60"
        >
          {exporting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
          Export CSV
        </button>
      </div>

      {summary && (
        <div className="mt-8 grid grid-cols-2 gap-4 lg:grid-cols-4">
          <Stat label="Collected" value={rupees(summary.paid_total)} sub={`Online ${rupees(summary.paid_online_total)} · Cash ${rupees(summary.paid_cod_total)}`} tone="text-accent" />
          <Stat label="Cash to collect" value={rupees(summary.cod_to_collect_total)} sub={`${summary.cod_to_collect_count} COD order${summary.cod_to_collect_count === 1 ? "" : "s"}`} tone="text-amber-700" />
          <Stat label="Online unpaid" value={rupees(summary.online_pending_total)} sub={`${summary.online_pending_count} pending or failed`} tone="text-emergency" />
          <Stat label="Refunded" value={rupees(summary.refunded_total)} sub={`${summary.refunded_count} refund${summary.refunded_count === 1 ? "" : "s"}`} tone="text-primary" />
        </div>
      )}

      <div className="mt-8 flex flex-wrap items-center gap-3">
        <div className="relative min-w-[220px] flex-1">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-soft" />
          <input
            value={qInput}
            onChange={(e) => setQInput(e.target.value)}
            placeholder="Search name, phone, email, receipt, order or gateway id"
            className={`${field} w-full pl-10`}
          />
        </div>
        <select value={status} onChange={(e) => { setStatus(e.target.value as PaymentStatus | ""); setPage(1); }} className={field} aria-label="Status">
          <option value="">All statuses</option>
          <option value="pending">Pending</option>
          <option value="paid">Paid</option>
          <option value="failed">Failed</option>
          <option value="refunded">Refunded</option>
        </select>
        <select value={method} onChange={(e) => { setMethod(e.target.value as PaymentMethod | ""); setPage(1); }} className={field} aria-label="Method">
          <option value="">All methods</option>
          <option value="online">Online</option>
          <option value="cod">Cash on Delivery</option>
        </select>
        <input type="date" value={dateFrom} onChange={(e) => { setDateFrom(e.target.value); setPage(1); }} className={field} aria-label="From date" />
        <input type="date" value={dateTo} onChange={(e) => { setDateTo(e.target.value); setPage(1); }} className={field} aria-label="To date" />
      </div>

      {error && <p className="mt-4 rounded-xl border border-emergency/30 bg-emergency-soft px-4 py-3 text-[13.5px] text-emergency">{error}</p>}

      <div className="mt-5 overflow-x-auto rounded-2xl border border-line bg-paper-raised">
        <table className="w-full min-w-[820px] text-left text-[13.5px]">
          <thead className="border-b border-line bg-paper text-[12px] uppercase tracking-wide text-ink-soft">
            <tr>
              <th className="px-4 py-3 font-semibold">Receipt</th>
              <th className="px-4 py-3 font-semibold">Patient</th>
              <th className="px-4 py-3 font-semibold">For</th>
              <th className="px-4 py-3 font-semibold">Method</th>
              <th className="px-4 py-3 font-semibold">Status</th>
              <th className="px-4 py-3 text-right font-semibold">Amount</th>
            </tr>
          </thead>
          <tbody>
            {loading && !list && (
              <tr><td colSpan={6} className="px-4 py-10 text-center"><Loader2 className="mx-auto h-5 w-5 animate-spin text-primary" /></td></tr>
            )}
            {list?.items.length === 0 && (
              <tr><td colSpan={6} className="px-4 py-10 text-center text-ink-soft">No payments match these filters.</td></tr>
            )}
            {list?.items.map((p) => (
              <Row key={p.id} p={p} onOpen={() => setOpenId(p.id)} />
            ))}
          </tbody>
        </table>
      </div>

      {list && list.total > 0 && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 text-[13px] text-ink-soft">
          <span>
            {(page - 1) * list.page_size + 1}–{Math.min(page * list.page_size, list.total)} of {list.total}
          </span>
          <div className="flex items-center gap-2">
            <button onClick={() => setPage((p) => p - 1)} disabled={page <= 1} className="rounded-full border border-line px-4 py-1.5 font-medium text-ink disabled:opacity-40">Previous</button>
            <span>Page {page} of {totalPages}</span>
            <button onClick={() => setPage((p) => p + 1)} disabled={page >= totalPages} className="rounded-full border border-line px-4 py-1.5 font-medium text-ink disabled:opacity-40">Next</button>
          </div>
        </div>
      )}

      <AnimatePresence>
        {openId && token && (
          <Drawer
            key={openId}
            id={openId}
            token={token}
            onClose={() => setOpenId(null)}
            onChanged={() => void load()}
          />
        )}
      </AnimatePresence>
    </div>
  );
}

function Row({ p, onOpen }: { p: PaymentAdmin; onOpen: () => void }) {
  return (
    <tr onClick={onOpen} className="cursor-pointer border-b border-line/70 last:border-0 hover:bg-primary-soft/40">
      <td className="px-4 py-3">
        <p className="font-mono-tight font-semibold text-ink">{p.receipt_no}</p>
        <p className="text-[12px] text-ink-soft">{fmtDateTime(p.created_at)}</p>
      </td>
      <td className="px-4 py-3">
        <p className="font-medium text-ink">{p.patient_name}</p>
        <p className="text-[12px] text-ink-soft">{p.patient_phone}</p>
      </td>
      <td className="px-4 py-3">
        <p className="font-mono-tight text-ink">
          {p.kind === "booking" ? "Booking" : "Order"} #{p.order_ref}
        </p>
        <p className="text-[12px] text-ink-soft">
          {p.item_label}
          {p.lab_names.length > 0 && ` · ${p.lab_names.join(", ")}`}
        </p>
      </td>
      <td className="px-4 py-3"><PaymentMethodTag method={p.method} /></td>
      <td className="px-4 py-3"><PaymentStatusBadge method={p.method} status={p.status} /></td>
      <td className="px-4 py-3 text-right font-mono-tight font-semibold text-ink">{rupees(p.amount)}</td>
    </tr>
  );
}

function Stat({ label, value, sub, tone }: { label: string; value: string; sub: string; tone: string }) {
  return (
    <div className="rounded-2xl border border-line bg-paper-raised p-5">
      <p className="text-[12px] font-semibold uppercase tracking-wide text-ink-soft">{label}</p>
      <p className={`mt-1.5 font-display text-2xl font-semibold ${tone}`}>{value}</p>
      <p className="mt-1 text-[12px] leading-snug text-ink-soft">{sub}</p>
    </div>
  );
}

function Drawer({ id, token, onClose, onChanged }: { id: string; token: string; onClose: () => void; onChanged: () => void }) {
  const [d, setD] = useState<PaymentAdminDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [note, setNote] = useState("");
  const [refundReason, setRefundReason] = useState("");
  const [refunding, setRefunding] = useState(false);
  const [adjusting, setAdjusting] = useState(false);
  const [newAmount, setNewAmount] = useState("");
  const [adjustReason, setAdjustReason] = useState("");

  const reload = useCallback(async () => {
    try {
      setD(await api.payments.adminDetail(token, id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't load this payment.");
    }
  }, [token, id]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- fetch this payment when the drawer opens
    void reload();
  }, [reload]);

  const act = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    setError(null);
    try {
      await fn();
      await reload();
      onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-[90] flex justify-end bg-ink/40" onClick={onClose}>
      <motion.aside
        initial={{ x: 40, opacity: 0 }}
        animate={{ x: 0, opacity: 1 }}
        exit={{ x: 40, opacity: 0 }}
        onClick={(e) => e.stopPropagation()}
        className="h-full w-full max-w-md overflow-y-auto bg-paper-raised p-6 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-3">
          <div>
            <p className="font-mono-tight text-[15px] font-semibold text-ink">{d?.receipt_no ?? "Payment"}</p>
            {d && <p className="text-[12.5px] text-ink-soft">{fmtDateTime(d.created_at)}</p>}
          </div>
          <button onClick={onClose} aria-label="Close" className="flex h-8 w-8 items-center justify-center rounded-full text-ink-soft hover:bg-paper">
            <X className="h-4 w-4" />
          </button>
        </div>

        {!d && !error && <Loader2 className="mx-auto mt-16 h-5 w-5 animate-spin text-primary" />}
        {error && <p className="mt-4 rounded-xl border border-emergency/30 bg-emergency-soft px-3.5 py-2.5 text-[13px] text-emergency">{error}</p>}

        {d && (
          <>
            <div className="mt-4 flex items-center justify-between">
              <PaymentStatusBadge method={d.method} status={d.status} />
              <span className="font-display text-2xl font-semibold text-ink">{rupees(d.amount)}</span>
            </div>

            <dl className="mt-5 space-y-2.5 text-[13.5px]">
              <Info label="Patient" value={`${d.patient_name} · ${d.patient_phone}`} />
              <Info label="Email" value={d.patient_email} />
              <Info label={d.kind === "booking" ? "Booking" : "Order"} value={`#${d.order_ref} (${d.order_status.replace("_", " ")}) · ${d.item_label}`} />
              {d.kind === "order" && <Info label="Labs" value={d.lab_names.join(", ") || "—"} />}
              <Info label={d.kind === "booking" ? "Visit date" : "Pickup date"} value={fmtDate(d.pickup_date)} />
              <Info label="Method" value={d.method === "cod" ? "Cash on Delivery" : `Online (${d.provider ?? "gateway"})`} />
              {d.paid_at && <Info label="Paid on" value={fmtDateTime(d.paid_at)} />}
              {d.provider_order_id && <Info label="Gateway order" value={d.provider_order_id} mono />}
              {d.provider_payment_id && <Info label="Gateway payment" value={d.provider_payment_id} mono />}
              {d.attempts > 0 && <Info label="Online attempts" value={String(d.attempts)} />}
              {d.collected_by_name && <Info label="Collected by" value={d.collected_by_name} />}
              {d.note && <Info label="Note" value={d.note} />}
              {d.failure_reason && <Info label="Last failure" value={d.failure_reason} />}
              {d.refund_reason && <Info label="Refund reason" value={`${d.refund_reason} (${fmtDateTime(d.refunded_at)})`} />}
            </dl>

            {(d.status === "pending" || d.status === "failed") && (
              <div className="mt-5">
                {!adjusting ? (
                  <button onClick={() => { setAdjusting(true); setNewAmount(String(d.amount)); }} className="text-[13px] font-medium text-primary hover:underline">
                    Change the amount…
                  </button>
                ) : (
                  <div className="rounded-xl border border-line p-4">
                    <p className="text-[13px] font-semibold text-ink">Set the final amount</p>
                    <p className="mt-1 text-[12px] text-ink-soft">Booking prices are starting prices. Change it before the patient pays, e.g. for several days of nursing.</p>
                    <div className="mt-2 flex items-center gap-2">
                      <span className="text-ink-soft">₹</span>
                      <input
                        type="number"
                        min="1"
                        step="0.01"
                        value={newAmount}
                        onChange={(e) => setNewAmount(e.target.value)}
                        className="w-32 rounded-xl border border-line bg-paper px-3 py-2 text-[13.5px] outline-none focus:border-primary"
                      />
                    </div>
                    <input
                      value={adjustReason}
                      onChange={(e) => setAdjustReason(e.target.value)}
                      placeholder="Reason (required), e.g. 3 days of nursing"
                      className="mt-2 w-full rounded-xl border border-line bg-paper px-3 py-2 text-[13.5px] outline-none focus:border-primary"
                    />
                    <div className="mt-3 flex gap-2">
                      <button
                        onClick={() =>
                          act(async () => {
                            await api.payments.adjustAmount(token, d.id, Number(newAmount), adjustReason);
                            setAdjusting(false);
                            setAdjustReason("");
                          })
                        }
                        disabled={busy || !(Number(newAmount) > 0) || adjustReason.trim().length < 3}
                        className="flex-1 rounded-full bg-primary py-2.5 text-[13.5px] font-semibold text-white hover:bg-primary-dark disabled:opacity-50"
                      >
                        {busy ? "Saving…" : "Save amount"}
                      </button>
                      <button onClick={() => setAdjusting(false)} className="rounded-full border border-line px-4 py-2.5 text-[13.5px] font-medium text-ink">Cancel</button>
                    </div>
                  </div>
                )}
              </div>
            )}

            {d.method === "cod" && d.status === "pending" && (
              <div className="mt-6 rounded-xl border border-line p-4">
                <p className="text-[13px] font-semibold text-ink">Cash received?</p>
                <input
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  placeholder="Note (optional), e.g. handed over by patient"
                  className="mt-2 w-full rounded-xl border border-line bg-paper px-3 py-2 text-[13.5px] outline-none focus:border-primary"
                />
                <button
                  onClick={() => act(() => api.payments.collect(token, d.id, note || undefined))}
                  disabled={busy}
                  className="mt-3 w-full rounded-full bg-primary py-2.5 text-[13.5px] font-semibold text-white hover:bg-primary-dark disabled:opacity-60"
                >
                  {busy ? "Saving…" : `Mark ${rupees(d.amount)} as collected`}
                </button>
              </div>
            )}

            {d.status === "paid" && (
              <div className="mt-6">
                {!refunding ? (
                  <button onClick={() => setRefunding(true)} className="text-[13px] font-medium text-emergency hover:underline">
                    Refund this payment…
                  </button>
                ) : (
                  <div className="rounded-xl border border-emergency/30 p-4">
                    <p className="text-[13px] font-semibold text-ink">Refund {rupees(d.amount)}</p>
                    <p className="mt-1 text-[12px] text-ink-soft">
                      This records the refund here. {d.method === "online" ? "With the test gateway no money moves; with Razorpay you will also refund from its dashboard until API refunds are wired in." : "Hand the cash back to the patient yourself."}
                    </p>
                    <input
                      value={refundReason}
                      onChange={(e) => setRefundReason(e.target.value)}
                      placeholder="Reason (required)"
                      className="mt-2 w-full rounded-xl border border-line bg-paper px-3 py-2 text-[13.5px] outline-none focus:border-primary"
                    />
                    <div className="mt-3 flex gap-2">
                      <button
                        onClick={() => act(async () => { await api.payments.refund(token, d.id, refundReason); setRefunding(false); })}
                        disabled={busy || refundReason.trim().length < 3}
                        className="flex-1 rounded-full bg-emergency py-2.5 text-[13.5px] font-semibold text-white disabled:opacity-50"
                      >
                        {busy ? "Refunding…" : "Confirm refund"}
                      </button>
                      <button onClick={() => setRefunding(false)} className="rounded-full border border-line px-4 py-2.5 text-[13.5px] font-medium text-ink">Cancel</button>
                    </div>
                  </div>
                )}
              </div>
            )}

            <h3 className="mt-8 text-[13px] font-semibold uppercase tracking-wide text-ink-soft">History</h3>
            <ol className="mt-3 space-y-3 border-l border-line pl-4">
              {d.events.map((e) => (
                <li key={e.id} className="relative">
                  <span className="absolute -left-[21px] top-1.5 h-2.5 w-2.5 rounded-full border-2 border-paper-raised bg-primary" />
                  <p className="text-[13.5px] font-medium text-ink">{EVENT_LABEL[e.event] ?? e.event}</p>
                  <p className="text-[12px] text-ink-soft">
                    {fmtDateTime(e.created_at)}
                    {e.actor_name ? ` · ${e.actor_name}${e.actor_role ? ` (${e.actor_role})` : ""}` : ""}
                  </p>
                  {e.detail && <p className="mt-0.5 text-[12px] text-ink-soft">{e.detail}</p>}
                </li>
              ))}
            </ol>
          </>
        )}
      </motion.aside>
    </div>
  );
}

function Info({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div className="flex justify-between gap-4">
      <dt className="shrink-0 text-ink-soft">{label}</dt>
      <dd className={`min-w-0 break-words text-right text-ink ${mono ? "font-mono-tight text-[12.5px]" : ""}`}>{value}</dd>
    </div>
  );
}

function Guard({ icon: Icon, title, message, cta }: { icon: typeof LogIn; title: string; message: string; cta?: { href: string; label: string } }) {
  return (
    <div className="mx-auto my-16 flex max-w-lg flex-col items-center rounded-2xl border border-line bg-paper-raised p-10 text-center shadow-sm shadow-ink/5">
      <div className="flex h-14 w-14 items-center justify-center rounded-full bg-primary-soft">
        <Icon className="h-6 w-6 text-primary" />
      </div>
      <h2 className="mt-5 font-display text-2xl font-semibold text-ink">{title}</h2>
      <p className="mt-2 text-[14.5px] text-ink-soft">{message}</p>
      {cta && <Link href={cta.href} className="mt-6 rounded-full bg-primary px-6 py-3 text-[14px] font-semibold text-white hover:bg-primary-dark">{cta.label}</Link>}
    </div>
  );
}
