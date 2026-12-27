"use client";
import Image from "next/image";
import Link from "next/link";
import { Nav } from "./nav";
import { Account } from "./account";
import { LanguageSwitcher, useLanguage } from "../shared/language-switcher";

export function Header() {
  const { lang } = useLanguage();
  return (
    <header
      lang={lang}
      className="sticky top-0 z-50 border-b border-slate-200 bg-white"
    >
      <div className="wrap flex h-[74px] items-center gap-3 sm:gap-6">
        <Link href="/" className="brand">
          <Image src="/icon.svg" alt="" width={44} height={40} priority />
          Jan Setu
        </Link>
        <Nav />
        <div className="ml-auto flex items-center gap-3 sm:gap-6">
          <LanguageSwitcher />
          <Account />
        </div>
      </div>
    </header>
  );
}
