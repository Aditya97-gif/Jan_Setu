import { LanguageProvider } from "@/components/shared/language-switcher";
import type { Metadata, Viewport } from "next";
import "./globals.css";
import { Header } from "@/components/layout/header";
import { Footer } from "@/components/layout/footer";

export const metadata: Metadata = {
  title: "Jan Setu — Bridging Citizens & Governance",
  description:
    "AI-powered civic platform connecting citizens to government services with transparency and accessibility.",
  keywords: ["governance", "civic tech", "India", "AI", "Jan Setu"],
  manifest: "/manifest.json",
  appleWebApp: {
    capable: true,
    statusBarStyle: "default",
    title: "Jan Setu",
  },
  icons: {
    icon: "/icon.svg",
  },
  openGraph: {
    title: "Jan Setu",
    description: "AI-powered civic platform for Indian citizens",
    type: "website",
    locale: "en_IN",
  },
};

export const viewport: Viewport = {
  themeColor: "#087b74",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        <meta name="mobile-web-app-capable" content="yes" />
        <meta name="format-detection" content="telephone=no" />
      </head>
      <body className="min-h-screen flex flex-col font-sans antialiased">
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:absolute focus:top-4 focus:left-4 z-[60] bg-white px-4 py-2 rounded-md text-primary-700 font-medium underline"
        >
          Skip to main content
        </a>
        <LanguageProvider>
          <Header />
          <main id="main-content" className="flex-1" tabIndex={-1}>
            {children}
          </main>
          <Footer />
        </LanguageProvider>
      </body>
    </html>
  );
}
