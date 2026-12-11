"use client";

import { useEffect, useRef, useState } from "react";
import { CheckCircle2, Loader2, Receipt } from "lucide-react";
import { api, ApiError, type PaymentBrief, type Payment, type StartPayment } from "@/lib/api";
import { fmtDateTime, rupees } from "@/lib/format";
import PaymentCheckout from "@/components/payments/PaymentCheckout";
import { PaymentMethodTag, PaymentStatusBadge } from "@/components/payments/PaymentBadge";

/**
 * Shows an order's payment and lets the patient act on it:
 * pay online (or retry), switch to cash, or switch from cash to online.
 */
export default function PaymentPanel({
  payment,
  token,
  onUpdated,
  autoStart = false,
}: {
  payment: PaymentBrief;
  token: string;
  onUpdated: (p: Payment | PaymentBrief) => void;
  /** Open the online checkout straight away (right after placing an online order). */
  autoStart?: boolean;
}) {
  const [session, setSession] = useState<StartPayment | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const autoStarted = useRef(false);
  const panelRef = useRef<HTMLDivElement>(null);

  // When the checkout window closes the page may be scrolled elsewhere; bring the result into view.
  const showResult = () =>
    setTimeout(() => panelRef.current?.scrollIntoView({ behavior: "smooth", block: "center" }), 150);

  const run = async (fn: () => Promise<void>) => {
    setBusy(true);
    setError(null);
    try {
      await fn();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't reach the server. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  const openCheckout = () => run(async () => setSession(await api.payments.start(token, payment.id)));
  const switchTo = (method: "cod" | "online") =>
    run(async () => {
      const updated = await api.payments.changeMethod(token, payment.id, method);
      onUpdated(updated);
      if (method === "online") setSession(await api.payments.start(token, payment.id));
    });

  useEffect(() => {
    if (autoStart && !autoStarted.current && payment.method === "online" && payment.status === "pending") {
      autoStarted.current = true;
      void openCheckout();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoStart]);

  const open = payment.status === "pending" || payment.status === "failed";
  const link = "text-[13px] font-medium text-primary hover:underline disabled:opacity-60";

  return (
    <div ref={panelRef} className="scroll-mt-24 rounded-xl border border-line bg-paper-raised p-4 text-left">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Receipt className="h-4 w-4 text-ink-soft" />
          <span className="text-[13px] font-semibold text-ink">Payment</span>
          <PaymentStatusBadge method={payment.method} status={payment.status} />
        </div>
        <span className="font-mono-tight text-[15px] font-semibold text-ink">{rupees(payment.amount)}</span>
      </div>

      <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-[12.5px] text-ink-soft">
        <PaymentMethodTag method={payment.method} />
        <span>Receipt {payment.receipt_no}</span>
        {payment.paid_at && <span>Paid {fmtDateTime(payment.paid_at)}</span>}
      </div>

      {payment.status === "paid" && (
        <p className="mt-3 flex items-center gap-1.5 text-[13px] text-accent">
          <CheckCircle2 className="h-4 w-4" />
          {payment.method === "cod" ? "Cash received. Thank you!" : "Payment received. Thank you!"}
        </p>
      )}

      {payment.status === "failed" && (
        <p className="mt-3 text-[13px] text-emergency">The online payment didn&apos;t go through. No order was lost, you can try again.</p>
      )}

      {payment.method === "cod" && payment.status === "pending" && (
        <p className="mt-3 text-[13px] text-ink-soft">
          Please keep <b className="text-ink">{rupees(payment.amount)}</b> ready. Pay the rider in cash at sample pickup.
        </p>
      )}

      {open && (
        <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2">
          {payment.method === "online" ? (
            <>
              <button
                onClick={openCheckout}
                disabled={busy}
                className="inline-flex items-center gap-2 rounded-full bg-primary px-5 py-2.5 text-[13.5px] font-semibold text-white hover:bg-primary-dark disabled:opacity-60"
              >
                {busy && <Loader2 className="h-4 w-4 animate-spin" />}
                {payment.status === "failed" ? "Try payment again" : `Pay ${rupees(payment.amount)} now`}
              </button>
              <button onClick={() => switchTo("cod")} disabled={busy} className={link}>
                Pay cash on delivery instead
              </button>
            </>
          ) : (
            <button onClick={() => switchTo("online")} disabled={busy} className={link}>
              Pay online instead
            </button>
          )}
        </div>
      )}

      {error && <p className="mt-2 text-[13px] text-emergency">{error}</p>}

      {session && (
        <PaymentCheckout
          session={session}
          token={token}
          onPaid={(p) => {
            setSession(null);
            onUpdated(p);
            showResult();
          }}
          onDismiss={(p) => {
            setSession(null);
            if (p) onUpdated(p);
            showResult();
          }}
        />
      )}
    </div>
  );
}
