"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import {
  ShieldCheck,
  Clock,
  Users,
  Sparkles,
  ArrowRight,
  MapPin,
  Eye,
  Target,
  CheckCircle2,
  Stethoscope,
  HeartPulse,
  TestTube2,
  Ambulance,
  PackageSearch,
  Pill,
  PhoneCall,
} from "lucide-react";
import VitalsDivider from "@/components/VitalsDivider";
import SectionHeading from "@/components/SectionHeading";
import OfferTileCard from "@/components/OfferTileCard";
import FaqItem from "@/components/FaqItem";
import ContactForm from "@/components/ContactForm";
import { homeOfferTiles, faqs, partners } from "@/lib/data";

const heroTiles = [
  { label: "Doctors", sub: "Video or home visit", href: "/doctors", icon: Stethoscope, tint: "primary" },
  { label: "Home Nursing", sub: "Care at home", href: "/nursing", icon: HeartPulse, tint: "accent" },
  { label: "Lab Tests", sub: "Sample collection at home", href: "/lab-partners", icon: TestTube2, tint: "primary" },
  { label: "Ambulance", sub: "Emergency support", href: "/ambulance", icon: Ambulance, tint: "accent" },
  { label: "Equipment", sub: "Rent or buy", href: "/equipment", icon: PackageSearch, tint: "primary" },
  { label: "Medicine Delivery", sub: "At your doorstep", href: "/booking?service=medicine-delivery", icon: Pill, tint: "accent" },
] as const;

const missionPoints = [
  "To bring professional healthcare services to people’s homes.",
  "To make medical consultations and diagnostic facilities easily accessible.",
  "To provide reliable nursing, critical care, and emergency support.",
  "To connect patients with qualified doctors and healthcare professionals.",
  "To simplify access to medical equipment, health insurance, and wellness services.",
  "To deliver patient-centric, affordable, and compassionate healthcare solutions.",
];

const whyUs = [
  {
    icon: ShieldCheck,
    title: "Verified Professionals",
    desc: "Every doctor, nurse and attendant is background-checked, licensed and trained.",
  },
  {
    icon: Clock,
    title: "Rapid Response",
    desc: "Average dispatch time of 18 minutes for emergencies, 90 minutes for scheduled care.",
  },
  {
    icon: Users,
    title: "Whole-Family Care",
    desc: "From newborn care to senior support — one platform for every stage of life.",
  },
  {
    icon: Sparkles,
    title: "Transparent Pricing",
    desc: "Upfront pricing on every service with no hidden fees or surprise charges.",
  },
];

export default function Home() {
  return (
    <div>
      {/* HERO */}
      <section className="relative overflow-hidden bg-paper">
        <div className="pointer-events-none absolute -top-40 right-[-10%] h-96 w-96 rounded-full bg-primary-soft blur-3xl" />
        <div className="pointer-events-none absolute -bottom-24 left-[-10%] h-80 w-80 rounded-full bg-accent-soft blur-3xl" />

        <div className="relative mx-auto grid max-w-7xl grid-cols-1 items-center gap-14 px-5 pb-6 pt-5 sm:pb-10 sm:pt-8 md:px-8 md:pb-28 md:pt-20 lg:grid-cols-2">
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55 }}
          >
            <h1 className="font-display text-[30px] font-semibold leading-[1.12] text-ink sm:text-[42px] lg:text-[52px]">
              Premium healthcare,
              <br />
              <span className="text-primary">delivered home.</span>
            </h1>

            <p className="mt-2.5 max-w-lg text-[14.5px] leading-relaxed text-ink-soft sm:mt-4 sm:text-[16px] md:mt-5">
              Book doctors, nurses, diagnostics, ambulances and full home-care
              setups in minutes — verified professionals, transparent pricing,
              round-the-clock support.
            </p>

            <div className="mt-5 flex flex-wrap items-center gap-3 sm:mt-6 md:mt-8">
              <Link
                href="/price-search"
                className="inline-flex items-center gap-2 rounded-full bg-primary px-6 py-3 text-[14.5px] font-semibold text-white shadow-sm shadow-primary/30 transition-transform hover:scale-[1.02] hover:bg-primary-dark"
              >
                <MapPin className="h-4 w-4" /> Compare lab prices near you
              </Link>
              <Link
                href="/booking"
                className="rounded-full border border-primary px-6 py-3 text-[14.5px] font-semibold text-primary transition-colors hover:bg-primary-soft"
              >
                Book a Visit
              </Link>
              <a
                href="tel:108"
                className="rounded-full border border-emergency/30 bg-emergency-soft px-6 py-3 text-[14.5px] font-semibold text-emergency transition-colors hover:bg-emergency/10"
              >
                Emergency: Call 108
              </a>
            </div>
          </motion.div>

          {/* Hero service shortcuts — desktop only (phones get the full list right below) */}
          <motion.div
            initial={{ opacity: 0, scale: 0.96 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.6, delay: 0.15 }}
            className="relative mx-auto hidden w-full max-w-[560px] lg:block"
          >
            <div className="rounded-[28px] border border-line bg-paper-raised p-6 shadow-xl shadow-primary/10">
              <p className="font-display text-[22px] font-semibold leading-snug text-ink">
                Your complete health solution, at home
              </p>
              <p className="mt-1 text-[13.5px] text-ink-soft">Tap a service to get started.</p>

              <div className="mt-5 grid grid-cols-2 gap-3">
                {heroTiles.map((t) => (
                  <Link
                    key={t.label}
                    href={t.href}
                    className="group flex items-center gap-3.5 rounded-2xl border border-line bg-paper p-3.5 transition-all hover:-translate-y-0.5 hover:border-primary/40 hover:shadow-md hover:shadow-primary/10 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
                  >
                    <span
                      className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${
                        t.tint === "accent" ? "bg-accent-soft text-accent" : "bg-primary-soft text-primary"
                      }`}
                    >
                      <t.icon className="h-5 w-5" />
                    </span>
                    <span className="min-w-0">
                      <span className="block text-[14.5px] font-semibold leading-tight text-ink">{t.label}</span>
                      <span className="mt-0.5 block text-[12.5px] leading-snug text-ink-soft">{t.sub}</span>
                    </span>
                    <ArrowRight className="ml-auto h-4 w-4 shrink-0 text-ink-soft/50 transition-transform group-hover:translate-x-0.5 group-hover:text-primary" />
                  </Link>
                ))}
              </div>

              <div className="mt-4 flex items-center justify-between gap-3 rounded-2xl bg-primary px-5 py-3.5 text-white">
                <div>
                  <p className="text-[12.5px] text-white/80">Need help right now?</p>
                  <p className="text-[15px] font-semibold">Call 9631655055 · 24/7</p>
                </div>
                <a
                  href="tel:9631655055"
                  className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white/15 transition-colors hover:bg-white/25"
                  aria-label="Call us"
                >
                  <PhoneCall className="h-5 w-5" />
                </a>
              </div>
            </div>
          </motion.div>
        </div>

        <VitalsDivider color="var(--line)" animate={false} />
      </section>

      {/* SERVICES */}
      <section id="services" className="mx-auto max-w-7xl scroll-mt-20 px-5 py-8 sm:py-14 md:px-8 md:py-20">
        <div className="flex flex-col items-start justify-between gap-6 sm:flex-row sm:items-end">
          <SectionHeading
            eyebrow="What we offer"
            title="Every Medical service your family needs"
            description="From routine diagnostics to critical home ICU setups — tap a tile to see what's inside."
          />
          <Link
            href="/services"
            className="flex shrink-0 items-center gap-1.5 text-[14px] font-semibold text-primary"
          >
            View all services <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        <div className="mt-10 grid grid-cols-1 items-start gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {homeOfferTiles.map((tile, i) => (
            <OfferTileCard key={tile.slug} tile={tile} index={i} />
          ))}
        </div>
      </section>

      {/* ABOUT */}
      <section id="about" className="bg-paper-raised py-16 md:py-20">
        <div className="mx-auto max-w-7xl px-5 md:px-8">
          <div className="grid grid-cols-1 items-start gap-10 lg:grid-cols-2 lg:gap-14">
            <div>
              <SectionHeading
                eyebrow="About Us"
                title="Your Trusted Partner for Complete Healthcare Solutions"
                description="We are a comprehensive healthcare solutions company committed to making quality healthcare accessible, convenient, and affordable for everyone."
              />
              <div className="mt-5 space-y-4 text-[14px] leading-relaxed text-ink-soft sm:text-[15px]">
                <p>
                  Our mission is to bring healthcare closer to people by integrating medical expertise,
                  professional nursing care, diagnostic services, emergency support, and advanced medical
                  facilities under one roof.
                </p>
                <p>
                  From doctor consultations and nursing services at home to ICU setup, diagnostic testing,
                  physiotherapy, ambulance assistance, and health insurance solutions, we provide a complete
                  range of healthcare services designed around the needs of patients and their families.
                </p>
                <p>
                  We believe that quality healthcare should not be limited to hospitals. With our network of
                  qualified healthcare professionals, medical experts, and service partners, we strive to
                  deliver reliable and personalized healthcare services at your doorstep.
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4">
              <div className="rounded-2xl bg-primary-soft p-7 sm:p-8">
                <p className="font-display text-2xl font-semibold italic leading-snug text-primary sm:text-3xl">
                  One Platform.
                  <br />
                  Complete Healthcare.
                  <br />
                  Care Beyond Boundaries.
                </p>
              </div>
              <div className="rounded-2xl border border-line p-6 sm:p-7">
                <div className="flex items-center gap-3">
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary-soft">
                    <Eye className="h-5 w-5 text-primary" />
                  </span>
                  <h3 className="font-display text-xl font-semibold text-ink">Our Vision</h3>
                </div>
                <p className="mt-3 text-[14px] leading-relaxed text-ink-soft sm:text-[15px]">
                  To become a trusted and leading integrated healthcare solutions provider, making quality
                  healthcare accessible to every individual and family.
                </p>
              </div>
            </div>
          </div>

          <div className="mt-6 rounded-2xl border border-line p-6 sm:p-8">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-soft">
                <Target className="h-5 w-5 text-accent" />
              </span>
              <h3 className="font-display text-xl font-semibold text-ink">Our Mission</h3>
            </div>
            <ul className="mt-5 grid grid-cols-1 gap-x-8 gap-y-3.5 md:grid-cols-2">
              {missionPoints.map((point) => (
                <li key={point} className="flex items-start gap-3 text-[14px] leading-relaxed text-ink-soft sm:text-[15px]">
                  <CheckCircle2 className="mt-0.5 h-[18px] w-[18px] shrink-0 text-accent" />
                  <span>{point}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* WHY CHOOSE US */}
      <section id="why-us" className="mx-auto max-w-7xl px-5 py-20 md:px-8">
        <SectionHeading
          eyebrow="Why choose us"
          title="Healthcare that earns your trust"
          align="center"
          className="mx-auto"
        />
        <div className="mt-12 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {whyUs.map((w, i) => (
            <motion.div
              key={w.title}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.4, delay: i * 0.08 }}
              className="rounded-2xl border border-line bg-paper-raised p-6"
            >
              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-accent-soft">
                <w.icon className="h-6 w-6 text-accent" />
              </div>
              <h3 className="mt-4 font-display text-[16.5px] font-semibold text-ink">
                {w.title}
              </h3>
              <p className="mt-2 text-[13.5px] leading-relaxed text-ink-soft">
                {w.desc}
              </p>
            </motion.div>
          ))}
        </div>
      </section>

      {/* PARTNERS */}
      <section className="mx-auto max-w-7xl px-5 py-16 md:px-8">
        <p className="text-center text-[13px] font-medium uppercase tracking-wide text-ink-soft">
          Trusted diagnostic & pharmacy partners
        </p>
        <div className="mt-8 flex flex-wrap items-center justify-center gap-x-10 gap-y-4">
          {partners.map((p) => (
            <span
              key={p}
              className="font-display text-[17px] font-medium text-ink-soft/60"
            >
              {p}
            </span>
          ))}
        </div>
      </section>

      {/* FAQ */}
      <section className="mx-auto max-w-4xl px-5 py-20 md:px-8">
        <SectionHeading
          eyebrow="FAQ"
          title="Questions, answered"
          align="center"
          className="mx-auto"
        />
        <div className="mt-10">
          {faqs.map((f) => (
            <FaqItem key={f.q} q={f.q} a={f.a} />
          ))}
        </div>
      </section>

      {/* CONTACT */}
      <section className="bg-paper-raised py-20">
        <div className="mx-auto grid max-w-6xl grid-cols-1 gap-14 px-5 md:px-8 lg:grid-cols-2">
          <div>
            <SectionHeading
              eyebrow="Get in touch"
              title="Have a question before booking?"
              description="Send us a message and our care coordinators will help you find the right service for your family."
            />
            <div className="mt-8 rounded-2xl border border-line p-6">
              <p className="text-[13.5px] font-medium text-ink">
                Prefer to talk now?
              </p>
              <p className="mt-1 text-[13.5px] text-ink-soft">
                Call our 24/7 care line at{" "}
                <span className="font-semibold text-primary">9631655055</span>
              </p>
            </div>
          </div>
          <ContactForm />
        </div>
      </section>
    </div>
  );
}
