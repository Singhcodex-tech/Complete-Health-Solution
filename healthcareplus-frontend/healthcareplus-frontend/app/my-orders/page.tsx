"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Loader2, LogIn, ClipboardList, MapPin, Clock, FlaskConical } from "lucide-react";
import { useAuth } from "@/contexts/AuthContext";
import { api, ApiError, type Booking, type Order, type OrderStatus, type Payment, type PaymentBrief } from "@/lib/api";
import { fmtDate, fmtDateTime, rupees } from "@/lib/format";
import SectionHeading from "@/components/SectionHeading";
import PaymentPanel from "@/components/payments/PaymentPanel";

const STATUS_LABEL: Record<OrderStatus, string> = {
  pending: "Placed",
  assigned: "Rider assigned",
  picked_up: "Sample picked up",
  at_lab: "At the lab",
  completed: "Completed",
  cancelled: "Cancelled",
};

export default function MyOrdersPage() {
  const { user, token, loading: authLoading } = useAuth();
  const [orders, setOrders] = useState<Order[] | null>(null);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!token) return;
    try {
      const [o, b] = await Promise.all([api.orders.mine(token), api.bookings.mine(token)]);
      setOrders(o);
      setBookings(b);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't load your orders. Is the backend running?");
    }
  }, [token]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial fetch of the patient's orders
    void load();
  }, [load]);

  const updatePayment = (orderId: string, p: Payment | PaymentBrief) =>
    setOrders((prev) =>
      prev ? prev.map((o) => (o.id === orderId && o.payment ? { ...o, payment: { ...o.payment, ...p } } : o)) : prev
    );

  const updateBookingPayment = (bookingId: string, p: Payment | PaymentBrief) =>
    setBookings((prev) =>
      prev.map((b) => (b.id === bookingId && b.payment ? { ...b, payment: { ...b.payment, ...p } } : b))
    );

  if (authLoading || (user && orders === null && !error)) {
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
        title="Log in to see your orders"
        message="Your lab test orders and payments appear here."
        cta={{ href: "/login?next=/my-orders", label: "Log In" }}
      />
    );
  }

  if (user.role !== "patient") {
    return <Guard icon={ClipboardList} title="Patient accounts only" message="Order history is available to patient accounts." />;
  }

  return (
    <div className="mx-auto max-w-3xl px-5 py-14 md:px-8">
      <SectionHeading
        eyebrow="My orders"
        title="Orders & payments"
        description="Track your sample pickups and see or complete the payment for each order."
      />

      {error && (
        <p className="mt-6 rounded-xl border border-emergency/30 bg-emergency-soft px-4 py-3 text-[13.5px] text-emergency">{error}</p>
      )}

      {orders && orders.length === 0 && bookings.length === 0 && !error && (
        <div className="mt-10 rounded-2xl border border-line bg-paper-raised p-10 text-center">
          <p className="text-[15px] font-medium text-ink">No orders yet.</p>
          <Link
            href="/lab-partners"
            className="mt-4 inline-block rounded-full bg-primary px-6 py-3 text-[14px] font-semibold text-white hover:bg-primary-dark"
          >
            Compare labs &amp; book a test
          </Link>
        </div>
      )}

      {orders && orders.length > 0 && (
        <h3 className="mt-10 text-[13px] font-semibold uppercase tracking-wide text-ink-soft">Lab test orders</h3>
      )}
      <div className="mt-3 space-y-5">
        {orders?.map((o) => {
          const labs = Array.from(new Set(o.items.map((i) => i.lab_company_name)));
          return (
            <div key={o.id} className="rounded-2xl border border-line bg-paper-raised p-5 shadow-sm shadow-ink/5">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <p className="text-[15px] font-semibold text-ink">Order #{o.id.slice(0, 8)}</p>
                  <p className="text-[12.5px] text-ink-soft">Placed {fmtDateTime(o.created_at)}</p>
                </div>
                <span className="rounded-full border border-primary/30 bg-primary-soft px-3 py-1 text-[12px] font-semibold text-primary">
                  {STATUS_LABEL[o.status]}
                </span>
              </div>

              <div className="mt-3 space-y-1.5 text-[13.5px] text-ink">
                <p className="flex items-start gap-2">
                  <FlaskConical className="mt-0.5 h-4 w-4 shrink-0 text-ink-soft" />
                  <span>
                    {o.items.map((i) => i.test_name).join(", ")}
                    <span className="text-ink-soft"> · {labs.join(", ")}</span>
                  </span>
                </p>
                <p className="flex items-start gap-2">
                  <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-ink-soft" />
                  {o.pickup_address}
                </p>
                <p className="flex items-center gap-2">
                  <Clock className="h-4 w-4 shrink-0 text-ink-soft" />
                  Pickup {fmtDate(o.pickup_date)} at {o.pickup_time.slice(0, 5)} · Total {rupees(o.total_amount)}
                </p>
              </div>

              <div className="mt-4">
                {o.payment && token ? (
                  <PaymentPanel payment={o.payment} token={token} onUpdated={(p) => updatePayment(o.id, p)} />
                ) : (
                  <p className="rounded-xl border border-line px-4 py-3 text-[13px] text-ink-soft">
                    No payment record for this older order.
                  </p>
                )}
              </div>
            </div>
          );
        })}
      </div>

      {bookings.length > 0 && (
        <>
          <h3 className="mt-10 text-[13px] font-semibold uppercase tracking-wide text-ink-soft">Service bookings</h3>
          <div className="mt-3 space-y-5">
            {bookings.map((b) => (
              <div key={b.id} className="rounded-2xl border border-line bg-paper-raised p-5 shadow-sm shadow-ink/5">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <p className="text-[15px] font-semibold text-ink">{b.service_slug.replace(/-/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}</p>
                    <p className="text-[12.5px] text-ink-soft">Booked {fmtDateTime(b.created_at)} · #{b.id.slice(0, 8)}</p>
                  </div>
                  <span className="rounded-full border border-primary/30 bg-primary-soft px-3 py-1 text-[12px] font-semibold capitalize text-primary">
                    {b.status.replace("_", " ")}
                  </span>
                </div>
                <p className="mt-3 flex items-center gap-2 text-[13.5px] text-ink">
                  <Clock className="h-4 w-4 shrink-0 text-ink-soft" />
                  {fmtDate(b.preferred_date)} at {b.preferred_time.slice(0, 5)}
                  {b.is_emergency && <span className="rounded-full bg-emergency-soft px-2 py-0.5 text-[11px] font-semibold text-emergency">Emergency</span>}
                </p>
                <div className="mt-4">
                  {b.payment && token ? (
                    <PaymentPanel payment={b.payment} token={token} onUpdated={(p) => updateBookingPayment(b.id, p)} />
                  ) : (
                    <p className="rounded-xl border border-line px-4 py-3 text-[13px] text-ink-soft">
                      Priced on request. Your coordinator will share the quote.
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </>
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
    <div className="mx-auto my-16 flex max-w-lg flex-col items-center rounded-2xl border border-line bg-paper-raised p-10 text-center shadow-sm shadow-ink/5">
      <div className="flex h-14 w-14 items-center justify-center rounded-full bg-primary-soft">
        <Icon className="h-6 w-6 text-primary" />
      </div>
      <h2 className="mt-5 font-display text-2xl font-semibold text-ink">{title}</h2>
      <p className="mt-2 text-[14.5px] text-ink-soft">{message}</p>
      {cta && (
        <Link href={cta.href} className="mt-6 rounded-full bg-primary px-6 py-3 text-[14px] font-semibold text-white hover:bg-primary-dark">
          {cta.label}
        </Link>
      )}
    </div>
  );
}
