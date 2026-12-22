import { Mail, MessageCircle, PhoneCall } from "lucide-react";
import SectionHeading from "@/components/SectionHeading";
import ContactForm from "@/components/ContactForm";

export default function ContactPage() {
  return (
    <div className="mx-auto max-w-7xl px-5 py-6 sm:py-10 md:px-8 md:py-14">
      <SectionHeading
        eyebrow="Contact us"
        title="We're here, day or night"
        description="Reach out for bookings, partnerships, or general questions — our care coordinators respond fast."
      />

      <div className="mt-5 grid grid-cols-1 gap-5 sm:mt-7 lg:mt-9 lg:grid-cols-[1.1fr_1fr] lg:gap-10">
        {/* Form first, then the other ways to reach us. */}
        <div className="rounded-2xl border border-line bg-paper-raised p-4 sm:p-6 md:p-8">
          <ContactForm />
        </div>

        <div className="space-y-3">
          <div className="flex items-center gap-3.5 rounded-2xl border border-line bg-paper-raised p-4">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-primary-soft">
              <PhoneCall className="h-5 w-5 text-primary" />
            </div>
            <div>
              <p className="text-[12.5px] text-ink-soft">Call us 24/7</p>
              <p className="text-[15px] font-semibold text-ink">9631655055</p>
            </div>
          </div>
          <div className="flex items-center gap-3.5 rounded-2xl border border-line bg-paper-raised p-4">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-accent-soft">
              <Mail className="h-5 w-5 text-accent" />
            </div>
            <div className="min-w-0">
              <p className="text-[12.5px] text-ink-soft">Email support</p>
              <p className="break-all text-[15px] font-semibold text-ink">care@healthcareplus.in</p>
            </div>
          </div>
          <a
            href="https://wa.me/919631655055"
            className="flex items-center gap-3.5 rounded-2xl border border-line bg-paper-raised p-4 transition-colors hover:border-accent"
          >
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-accent-soft">
              <MessageCircle className="h-5 w-5 text-accent" />
            </div>
            <div>
              <p className="text-[12.5px] text-ink-soft">Chat on WhatsApp</p>
              <p className="text-[15px] font-semibold text-ink">+91 96316 55055</p>
            </div>
          </a>
        </div>
      </div>
    </div>
  );
}
