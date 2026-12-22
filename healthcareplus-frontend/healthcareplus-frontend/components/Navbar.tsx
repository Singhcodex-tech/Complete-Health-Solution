"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Menu, X, PhoneCall, LogIn, LogOut, LayoutDashboard, ChevronDown, Stethoscope, FlaskConical, ClipboardList, CalendarCheck, Search, IndianRupee, ShoppingBag, PackageCheck, type LucideIcon } from "lucide-react";
import HeaderSearch from "@/components/HeaderSearch";
import Logo from "@/components/Logo";
import { useAuth } from "@/contexts/AuthContext";

const links = [
  { href: "/services", label: "Services" },
  { href: "/doctors", label: "Doctors" },
  { href: "/nursing", label: "Nursing" },
  { href: "/ambulance", label: "Ambulance" },
  { href: "/equipment", label: "Equipment" },
  { href: "/insurance", label: "Insurance" },
  { href: "/contact", label: "Contact" },
];

const adminLinks = [
  { href: "/admin/doctors", label: "Doctors", icon: Stethoscope },
  { href: "/admin/labs", label: "Labs", icon: FlaskConical },
  { href: "/admin/orders", label: "Orders", icon: ClipboardList },
  { href: "/admin/bookings", label: "Bookings", icon: CalendarCheck },
  { href: "/admin/payments", label: "Payments", icon: IndianRupee },
];

/** Round icon button used in the header. The label shows as a tooltip and is read by screen readers. */
const iconBtn =
  "group relative flex h-10 w-10 shrink-0 items-center justify-center rounded-full border transition-colors";
function Tooltip({ label }: { label: string }) {
  return (
    <span className="pointer-events-none absolute left-1/2 top-[calc(100%+8px)] z-50 -translate-x-1/2 whitespace-nowrap rounded-md bg-ink px-2.5 py-1 text-[11.5px] font-medium text-white opacity-0 shadow-lg transition-opacity duration-150 group-hover:opacity-100 group-focus-visible:opacity-100">
      {label}
    </span>
  );
}
function NavIconLink({ href, label, icon: Icon, active }: { href: string; label: string; icon: LucideIcon; active?: boolean }) {
  return (
    <Link
      href={href}
      aria-label={label}
      aria-current={active ? "page" : undefined}
      className={`${iconBtn} ${
        active
          ? "border-primary bg-primary text-white shadow-sm shadow-primary/30"
          : "border-primary/30 bg-primary-soft text-primary hover:border-primary hover:bg-primary hover:text-white"
      }`}
    >
      <Icon className="h-[18px] w-[18px]" strokeWidth={2} />
      <Tooltip label={label} />
    </Link>
  );
}

export default function Navbar() {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const [adminMenuOpen, setAdminMenuOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const pathname = usePathname();
  const { user, logout, loading } = useAuth();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll);
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (!adminMenuOpen) return;
    const close = () => setAdminMenuOpen(false);
    window.addEventListener("click", close);
    return () => window.removeEventListener("click", close);
  }, [adminMenuOpen]);

  return (
    <header
      className={`fixed top-0 left-0 right-0 z-50 transition-all duration-300 ${
        scrolled
          ? "bg-paper-raised/90 backdrop-blur-md border-b border-line shadow-[0_1px_0_0_rgba(11,32,54,0.04)]"
          : "bg-transparent"
      }`}
    >
      <div className="mx-auto flex h-20 max-w-7xl items-center justify-between px-5 md:px-8">
        <Link href="/" aria-label="Genki Services home" className="flex shrink-0 items-center mr-6 lg:mr-10">
          <Logo priority />
        </Link>

        <nav className="hidden items-center gap-5 xl:flex">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className="whitespace-nowrap text-[14.5px] font-medium text-ink-soft transition-colors hover:text-primary"
            >
              {l.label}
            </Link>
          ))}
        </nav>

        <div className="hidden items-center gap-2.5 xl:flex">
          <button
            onClick={() => {
              setSearchOpen((v) => !v);
              setOpen(false);
            }}
            aria-label="Search"
            aria-expanded={searchOpen}
            className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full border text-ink-soft transition-colors hover:border-primary hover:text-primary ${
              searchOpen ? "border-primary bg-primary-soft text-primary" : "border-line"
            }`}
          >
            {searchOpen ? <X className="h-4 w-4" /> : <Search className="h-4 w-4" />}
          </button>
          <a
            href="tel:+919631655055"
            aria-label="Call 9631655055"
            className="hidden shrink-0 items-center gap-2 whitespace-nowrap border-l border-line pl-4 ml-1 text-[14.5px] font-medium text-ink-soft hover:text-primary xl:flex"
          >
            <PhoneCall className="h-4 w-4 shrink-0" />
            <span className="hidden 2xl:inline">9631655055</span>
          </a>

          {!loading && user ? (
            <div className="flex shrink-0 items-center gap-2">
              {user.role === "admin" && (
                <div className="relative">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      setAdminMenuOpen((v) => !v);
                    }}
                    className="flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-full border border-primary/30 bg-primary-soft px-3.5 py-2 text-[13.5px] font-semibold text-primary hover:bg-primary/10"
                  >
                    <LayoutDashboard className="h-4 w-4 shrink-0" /> Admin
                    <ChevronDown className={`h-3.5 w-3.5 shrink-0 transition-transform ${adminMenuOpen ? "rotate-180" : ""}`} />
                  </button>
                  <AnimatePresence>
                    {adminMenuOpen && (
                      <motion.div
                        initial={{ opacity: 0, y: -6 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -6 }}
                        transition={{ duration: 0.15 }}
                        onClick={(e) => e.stopPropagation()}
                        className="absolute right-0 top-[calc(100%+8px)] w-44 overflow-hidden rounded-xl border border-line bg-paper-raised shadow-lg shadow-ink/10"
                      >
                        {adminLinks.map((l) => (
                          <Link
                            key={l.href}
                            href={l.href}
                            onClick={() => setAdminMenuOpen(false)}
                            className="flex items-center gap-2.5 px-4 py-2.5 text-[13.5px] font-medium text-ink-soft hover:bg-primary-soft hover:text-primary"
                          >
                            <l.icon className="h-4 w-4 shrink-0" /> {l.label}
                          </Link>
                        ))}
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              )}
              {user.role === "rider" && (
                <NavIconLink
                  href="/rider/dashboard"
                  label="My Orders"
                  icon={PackageCheck}
                  active={pathname.startsWith("/rider/dashboard")}
                />
              )}
              {user.role === "patient" && (
                <NavIconLink
                  href="/my-orders"
                  label="My Orders"
                  icon={ShoppingBag}
                  active={pathname.startsWith("/my-orders")}
                />
              )}
              <div className="flex shrink-0 items-center gap-2 rounded-full border border-line py-1.5 pl-1.5 pr-3.5">
                <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary-soft text-[12px] font-semibold text-primary">
                  {user.full_name.charAt(0).toUpperCase()}
                </div>
                <span className="max-w-[110px] truncate whitespace-nowrap text-[13.5px] font-medium text-ink">
                  {user.full_name.split(" ")[0]}
                </span>
              </div>
              <button
                onClick={logout}
                aria-label="Log out"
                className={`${iconBtn} border-line text-ink-soft hover:border-emergency hover:bg-emergency-soft hover:text-emergency`}
              >
                <LogOut className="h-[18px] w-[18px]" strokeWidth={2} />
                <Tooltip label="Log out" />
              </button>
            </div>
          ) : (
            !loading && (
              <Link
                href="/login"
                className="flex h-10 shrink-0 items-center gap-2 whitespace-nowrap rounded-full bg-primary px-5 text-[14.5px] font-semibold text-white shadow-sm shadow-primary/30 transition-transform hover:scale-[1.03] hover:bg-primary-dark"
              >
                <LogIn className="h-[18px] w-[18px]" strokeWidth={2} /> Log In
              </Link>
            )
          )}
        </div>

        <div className="flex items-center gap-2 xl:hidden">
          <button
            className={`flex h-10 w-10 items-center justify-center rounded-full border text-ink ${searchOpen ? "border-primary bg-primary-soft text-primary" : "border-line"}`}
            onClick={() => {
              setSearchOpen((v) => !v);
              setOpen(false);
            }}
            aria-label="Search"
            aria-expanded={searchOpen}
          >
            {searchOpen ? <X className="h-5 w-5" /> : <Search className="h-5 w-5" />}
          </button>
          <button
            className="flex h-10 w-10 items-center justify-center rounded-full border border-line text-ink"
            onClick={() => {
              setOpen((v) => !v);
              setSearchOpen(false);
            }}
            aria-label="Toggle menu"
          >
            {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>
      </div>

      <AnimatePresence>{searchOpen && <HeaderSearch onClose={() => setSearchOpen(false)} />}</AnimatePresence>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25, ease: "easeInOut" }}
            className="overflow-hidden border-t border-line bg-paper-raised xl:hidden"
          >
            <div className="flex flex-col gap-1 px-5 py-4">
              {links.map((l) => (
                <Link
                  key={l.href}
                  href={l.href}
                  onClick={() => setOpen(false)}
                  className="rounded-lg px-3 py-2.5 text-[15px] font-medium text-ink-soft hover:bg-primary-soft hover:text-primary"
                >
                  {l.label}
                </Link>
              ))}
              {!loading && user?.role === "admin" && (
                <div className="mt-2 space-y-1.5">
                  <p className="px-3 text-[11.5px] font-semibold uppercase tracking-wide text-ink-soft">
                    Admin
                  </p>
                  {adminLinks.map((l) => (
                    <Link
                      key={l.href}
                      href={l.href}
                      onClick={() => setOpen(false)}
                      className="flex items-center gap-2 rounded-lg border border-primary/30 bg-primary-soft px-3 py-2.5 text-[15px] font-semibold text-primary"
                    >
                      <l.icon className="h-4 w-4" /> {l.label}
                    </Link>
                  ))}
                </div>
              )}
              {!loading && user?.role === "rider" && (
                <Link
                  href="/rider/dashboard"
                  onClick={() => setOpen(false)}
                  className="mt-2 flex items-center gap-2 rounded-lg border border-primary/30 bg-primary-soft px-3 py-2.5 text-[15px] font-semibold text-primary"
                >
                  <LayoutDashboard className="h-4 w-4" /> My Orders
                </Link>
              )}
              {!loading && user?.role === "patient" && (
                <Link
                  href="/my-orders"
                  onClick={() => setOpen(false)}
                  className="mt-2 flex items-center gap-2 rounded-lg border border-primary/30 bg-primary-soft px-3 py-2.5 text-[15px] font-semibold text-primary"
                >
                  <ShoppingBag className="h-4 w-4" /> My Orders
                </Link>
              )}
              {!loading && user ? (
                <div className="mt-2 flex items-center justify-between rounded-lg border border-line px-3 py-2.5">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-8 w-8 items-center justify-center rounded-full bg-primary-soft text-[12px] font-semibold text-primary">
                      {user.full_name.charAt(0).toUpperCase()}
                    </div>
                    <span className="text-[14px] font-medium text-ink">
                      {user.full_name}
                    </span>
                  </div>
                  <button
                    onClick={() => {
                      logout();
                      setOpen(false);
                    }}
                    className="text-[13px] font-semibold text-emergency"
                  >
                    Log out
                  </button>
                </div>
              ) : (
                <Link
                  href="/login"
                  onClick={() => setOpen(false)}
                  className="mt-2 flex items-center gap-2 rounded-lg border border-primary/30 bg-primary-soft px-3 py-2.5 text-[15px] font-semibold text-primary"
                >
                  <LogIn className="h-4 w-4" /> Log In / Sign Up
                </Link>
              )}
              <Link
                href="/booking"
                onClick={() => setOpen(false)}
                className="mt-2 rounded-full bg-primary px-5 py-3 text-center text-[15px] font-semibold text-white"
              >
                Book a Visit
              </Link>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  );
}
