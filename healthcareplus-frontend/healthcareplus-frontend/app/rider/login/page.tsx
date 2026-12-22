"use client";

import { Suspense } from "react";
import { Bike } from "lucide-react";
import OtpLoginForm from "@/components/OtpLoginForm";

export default function RiderLoginPage() {
  return (
    <Suspense fallback={null}>
      <OtpLoginForm
        title="Rider Sign In"
        subtitle="Sample pickup & delivery — Genki Services field app."
        icon={Bike}
        emailPlaceholder="Rider email"
        redirectTo="/rider/dashboard"
      />
    </Suspense>
  );
}
