"use client";

import { Suspense } from "react";
import { ShieldCheck } from "lucide-react";
import OtpLoginForm from "@/components/OtpLoginForm";

export default function AdminLoginPage() {
  return (
    <Suspense fallback={null}>
      <OtpLoginForm
        title="Admin Sign In"
        subtitle="Two-step sign-in: password, then a code sent to your phone."
        icon={ShieldCheck}
        emailPlaceholder="Admin email"
        redirectTo="/admin/labs"
        allowedRole="admin"
      />
    </Suspense>
  );
}
