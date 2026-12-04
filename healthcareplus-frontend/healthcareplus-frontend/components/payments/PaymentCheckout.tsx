"use client";

import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { X, Lock, FlaskConical, Loader2, Smartphone, CreditCard, Landmark } from "lucide-react";
import { api, ApiError, type Payment, type StartPayment } from "@/lib/api";
import { rupees } from "@/lib/format";

type Tab = "upi" | "card" | "netbanking";

/**
 * Checkout window for an online payment.
 *
 * Today it renders the built-in TEST gateway (provider "mock"). When Razorpay is
 * added, handle `session.provider === "razorpay"` here: load
 * https://checkout.razorpay.com/v1/checkout.js, open it with session.key_id and
 * session.provider_order_id, and in its success handler call api.payments.verify()
 * with the razorpay_payment_id / razorpay_signature it returns (same call the
 * mock uses below). Nothing else in the app has to change.
 */
export default function PaymentCheckout({
  session,
  token,
  onPaid,
  onDismiss,
}: {
  session: StartPayment;
  token: string;
  onPaid: (payment: Payment) => void;
  /** Closed or declined: the payment is already marked failed on the server. */
  onDismiss: (payment: Payment | null) => void;
}) {
  const [tab, setTab] = useState<Tab>("upi");
  const [busy, setBusy] = useState<"pay" | "fail" | "close" | null>(null);
  const [error, setError] = useState<string | null>(null);

  const amount = session.amount_paise / 100;

  const fail = async (reason: string, mode: "fail" | "close") => {
    setBusy(mode);
    setError(null);
    try {
      onDismiss(await api.payments.fail(token, session.payment_id, reason));
    } catch (err) {
      // Even if the server call fails the window should still close.
      void err;
      onDismiss(null);
    }
  };

  const pay = async () => {
    setBusy("pay");
    setError(null);
    try {
      // Test gateway: "the customer pays", then we confirm it exactly like a real gateway callback.
      const proof = await api.payments.mockPay(token, session.payment_id);
      onPaid(await api.payments.verify(token, session.payment_id, proof));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't reach the server. Please try again.");
      setBusy(null);
    }
  };

  const tabs: { id: Tab; label: string; icon: typeof Smartphone }[] = [
    { id: "upi", label: "UPI", icon: Smartphone },
    { id: "card", label: "Card", icon: CreditCard },
    { id: "netbanking", label: "Netbanking", icon: Landmark },
  ];
  const input =
    "w-full rounded-xl border border-line bg-paper px-3.5 py-2.5 text-[14px] text-ink outline-none focus:border-primary";

  if (session.provider !== "mock") {
    return (
      <Overlay>
        <div className="p-6 text-center text-[14px] text-ink-soft">
          This payment gateway isn&apos;t available in this build.
          <button onClick={() => onDismiss(null)} className="mt-4 block w-full rounded-full border border-line py-2.5 font-semibold text-ink">
            Close
          </button>
        </div>
      </Overlay>
    );
  }

  return (
    <Overlay>
      <div className="flex items-center justify-between border-b border-line px-5 py-4">
        <div>
          <p className="font-display text-[17px] font-semibold text-ink">Jeevan Pay</p>
          <p className="text-[12px] text-ink-soft">Receipt {session.receipt_no}</p>
        </div>
        <button
          onClick={() => fail("Payment window closed", "close")}
          disabled={busy !== null}
          aria-label="Close payment window"
          className="flex h-8 w-8 items-center justify-center rounded-full text-ink-soft hover:bg-paper disabled:opacity-50"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <div className="flex items-start gap-2 bg-amber-50 px-5 py-2.5 text-[12px] text-amber-800">
        <FlaskConical className="mt-0.5 h-3.5 w-3.5 shrink-0" />
        <span>
          <b>Test mode.</b> This is a practice gateway. No real money is charged.
        </span>
      </div>

      <div className="px-5 pb-5 pt-4">
        <div className="flex items-baseline justify-between">
          <span className="text-[13px] text-ink-soft">Amount to pay</span>
          <span className="font-display text-2xl font-semibold text-ink">{rupees(amount)}</span>
        </div>

        <div className="mt-4 grid grid-cols-3 gap-1 rounded-full border border-line bg-paper p-1">
          {tabs.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              className={`flex items-center justify-center gap-1.5 rounded-full py-2 text-[12.5px] font-semibold transition-colors ${
                tab === t.id ? "bg-primary text-white" : "text-ink-soft hover:text-ink"
              }`}
            >
              <t.icon className="h-3.5 w-3.5" /> {t.label}
            </button>
          ))}
        </div>

        <div className="mt-4 space-y-3">
          {tab === "upi" && (
            <>
              <input className={input} defaultValue="success@upi" aria-label="UPI ID" />
              <p className="text-[12px] text-ink-soft">Any UPI ID works in test mode.</p>
            </>
          )}
          {tab === "card" && (
            <>
              <input className={input} defaultValue="4111 1111 1111 1111" aria-label="Card number" />
              <div className="grid grid-cols-2 gap-3">
                <input className={input} defaultValue="12 / 30" aria-label="Expiry" />
                <input className={input} defaultValue="123" aria-label="CVV" />
              </div>
              <p className="text-[12px] text-ink-soft">Test card details are pre-filled.</p>
            </>
          )}
          {tab === "netbanking" && (
            <select className={input} defaultValue="Test Bank" aria-label="Bank">
              <option>Test Bank</option>
              <option>Demo National Bank</option>
              <option>Sample Co-operative Bank</option>
            </select>
          )}
        </div>

        <AnimatePresence>
          {error && (
            <motion.p
              initial={{ opacity: 0, y: -4 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0 }}
              className="mt-3 rounded-xl border border-emergency/30 bg-emergency-soft px-3.5 py-2.5 text-[13px] text-emergency"
            >
              {error}
            </motion.p>
          )}
        </AnimatePresence>

        <button
          onClick={pay}
          disabled={busy !== null}
          className="mt-5 flex w-full items-center justify-center gap-2 rounded-full bg-primary py-3.5 text-[14.5px] font-semibold text-white transition-colors hover:bg-primary-dark disabled:opacity-60"
        >
          {busy === "pay" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Lock className="h-4 w-4" />}
          {busy === "pay" ? "Processing…" : `Pay ${rupees(amount)}`}
        </button>
        <button
          onClick={() => fail("Payment declined (simulated failure)", "fail")}
          disabled={busy !== null}
          className="mt-2 w-full py-2 text-center text-[12.5px] font-medium text-ink-soft hover:text-emergency disabled:opacity-60"
        >
          {busy === "fail" ? "Declining…" : "Simulate a failed payment"}
        </button>
      </div>
    </Overlay>
  );
}

function Overlay({ children }: { children: React.ReactNode }) {
  return (
    <div className="fixed inset-0 z-[100] flex items-end justify-center bg-ink/50 p-0 sm:items-center sm:p-4" role="dialog" aria-modal="true">
      <motion.div
        initial={{ opacity: 0, y: 24 }}
        animate={{ opacity: 1, y: 0 }}
        className="max-h-[92vh] w-full overflow-y-auto rounded-t-3xl bg-paper-raised shadow-2xl sm:max-w-md sm:rounded-3xl"
      >
        {children}
      </motion.div>
    </div>
  );
}
