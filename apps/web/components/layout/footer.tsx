"use client";
import Link from "next/link";
import { useLanguage } from "../shared/language-switcher";
import { home } from "@/messages/home";

export function Footer() {
  const { lang } = useLanguage();
  return (
    <footer
      lang={lang}
      className="border-t bg-white py-6 text-sm text-slate-600"
    >
      <div className="wrap flex flex-wrap items-center justify-between gap-3">
        <Link href="/" className="font-bold text-slate-800">
          Jan Setu <span className="ml-1 font-normal">जन सेतु</span>
        </Link>
        <p>{home[lang].note}</p>
        <Link href="/dashboard" className="hover:underline">
          {home[lang].dashboard}
        </Link>
      </div>
    </footer>
  );
}
