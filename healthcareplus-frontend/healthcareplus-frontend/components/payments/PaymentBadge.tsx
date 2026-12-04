import { Banknote, CreditCard } from "lucide-react";
import type { PaymentMethod, PaymentStatus } from "@/lib/api";

export const PAYMENT_STATUS_LABEL: Record<PaymentStatus, string> = {
  pending: "Pending",
  paid: "Paid",
  failed: "Failed",
  refunded: "Refunded",
  cancelled: "Cancelled",
};

const STATUS_COLOR: Record<PaymentStatus, string> = {
  pending: "text-amber-700 bg-amber-50 border-amber-200",
  paid: "text-accent bg-accent-soft border-accent/30",
  failed: "text-emergency bg-emergency-soft border-emergency/30",
  refunded: "text-primary bg-primary-soft border-primary/30",
  cancelled: "text-ink-soft bg-paper border-line",
};

export const PAYMENT_METHOD_LABEL: Record<PaymentMethod, string> = {
  cod: "Cash on Delivery",
  online: "Online",
};

/** COD pending reads better as "Cash due" than a generic "Pending". */
export function paymentStatusText(method: PaymentMethod, status: PaymentStatus): string {
  if (status === "pending" && method === "cod") return "Cash due";
  return PAYMENT_STATUS_LABEL[status];
}

export function PaymentStatusBadge({ method, status }: { method: PaymentMethod; status: PaymentStatus }) {
  return (
    <span
      className={`inline-flex items-center whitespace-nowrap rounded-full border px-2.5 py-0.5 text-[11.5px] font-semibold ${STATUS_COLOR[status]}`}
    >
      {paymentStatusText(method, status)}
    </span>
  );
}

export function PaymentMethodTag({ method }: { method: PaymentMethod }) {
  const Icon = method === "cod" ? Banknote : CreditCard;
  return (
    <span className="inline-flex items-center gap-1 whitespace-nowrap text-[12px] font-medium text-ink-soft">
      <Icon className="h-3.5 w-3.5" /> {PAYMENT_METHOD_LABEL[method]}
    </span>
  );
}
