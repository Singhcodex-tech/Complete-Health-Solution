"use client";

import { Banknote, CreditCard, Check } from "lucide-react";
import type { PaymentMethod } from "@/lib/api";

const OPTIONS: { id: PaymentMethod; title: string; hint: string; icon: typeof Banknote }[] = [
  { id: "online", title: "Pay online", hint: "UPI, card or netbanking. Secure and instant.", icon: CreditCard },
  { id: "cod", title: "Cash on Delivery (COD)", hint: "Pay in cash to our rider at sample pickup.", icon: Banknote },
];

export default function PaymentMethodPicker({
  value,
  onChange,
  compact = false,
}: {
  value: PaymentMethod;
  onChange: (m: PaymentMethod) => void;
  /** Tighter cards for forms that should fit on one screen. */
  compact?: boolean;
}) {
  return (
    <fieldset>
      <legend className={`flex items-center gap-1.5 text-[13px] font-semibold text-ink ${compact ? "sr-only" : ""}`}>
        <Banknote className="h-3.5 w-3.5" /> Payment method
      </legend>
      <div className={`${compact ? "" : "mt-2"} grid gap-3 sm:grid-cols-2`}>
        {OPTIONS.map((o) => {
          const active = value === o.id;
          return (
            <label
              key={o.id}
              className={`relative flex cursor-pointer items-start gap-3 rounded-xl border transition-colors ${
                compact ? "px-3.5 py-2.5" : "p-4"
              } ${
                active ? "border-primary bg-primary-soft/60" : "border-line bg-paper-raised hover:border-primary/40"
              }`}
            >
              <input
                type="radio"
                name="payment_method"
                value={o.id}
                checked={active}
                onChange={() => onChange(o.id)}
                className="sr-only"
              />
              <o.icon className={`mt-0.5 h-5 w-5 shrink-0 ${active ? "text-primary" : "text-ink-soft"}`} />
              <span className="min-w-0">
                <span className="block text-[14px] font-semibold text-ink">{o.title}</span>
                <span className="mt-0.5 block text-[12.5px] leading-snug text-ink-soft">{o.hint}</span>
              </span>
              {active && <Check className="absolute right-3 top-3 h-4 w-4 text-primary" />}
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}
