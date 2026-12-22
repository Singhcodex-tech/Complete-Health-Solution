import type { Metadata } from "next";
import { Fraunces, Inter, IBM_Plex_Mono, Noto_Serif_Devanagari } from "next/font/google";
import "./globals.css";
import Navbar from "@/components/Navbar";
import Footer from "@/components/Footer";
import EmergencyButton from "@/components/EmergencyButton";
import { AuthProvider } from "@/contexts/AuthContext";
import { LocationProvider } from "@/contexts/LocationContext";
import LocationPrompt from "@/components/LocationPrompt";
import WelcomeSplash from "@/components/WelcomeSplash";

const fraunces = Fraunces({
  subsets: ["latin"],
  variable: "--font-fraunces",
  weight: ["400", "500", "600", "700"],
  style: ["normal", "italic"],
});

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

const notoDevanagari = Noto_Serif_Devanagari({
  subsets: ["devanagari", "latin"],
  variable: "--font-deva",
  weight: ["500", "600", "700"],
  display: "swap",
});

const plexMono = IBM_Plex_Mono({
  subsets: ["latin"],
  variable: "--font-plex-mono",
  weight: ["400", "500"],
});

export const metadata: Metadata = {
  title: "Genki Services | Premium Care, At Your Doorstep",
  description:
    "Genki Services connects patients with doctors, nurses, ambulances, diagnostics and home care — all in one trusted platform.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        {/* Without JavaScript the welcome screen could never be dismissed, so hide it. */}
        <noscript>
          <style>{".genki-splash{display:none !important}"}</style>
        </noscript>
      </head>
      <body
        className={`${fraunces.variable} ${inter.variable} ${plexMono.variable} ${notoDevanagari.variable} antialiased`}
      >
        <WelcomeSplash />
        <AuthProvider>
          <LocationProvider>
            <Navbar />
            <main className="pt-20">{children}</main>
            <Footer />
            <EmergencyButton />
            <LocationPrompt />
          </LocationProvider>
        </AuthProvider>
      </body>
    </html>
  );
}
