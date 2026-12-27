"use client";

import Link from "next/link";
import Image from "next/image";
import { ArrowDown, ArrowRight, ChartNoAxesColumn } from "lucide-react";
import { useLanguage } from "@/components/shared/language-switcher";
import { modules } from "@/lib/modules";
import { home } from "@/messages/home";

export default function HomePage() {
  const { lang } = useLanguage();
  const copy = home[lang];
  return (
    <div lang={lang}>
      <section className="hero">
        <Image
          className="skyline"
          src="/skyline.webp"
          alt=""
          width={1774}
          height={887}
          unoptimized
          priority
        />
        <div className="wrap relative">
          <div className="hero-copy">
            <p className="eyebrow">{copy.badge}</p>
            <h1>
              {copy.title}
              <span>{copy.accent}</span>
            </h1>
            <p className="intro">{copy.intro}</p>
            <div className="flex flex-wrap gap-3">
              <a className="action" href="#citizen-services">
                {copy.explore}
                <ArrowDown size={18} />
              </a>
              <Link className="action secondary" href="/dashboard">
                <ChartNoAxesColumn size={19} strokeWidth={2.5} />
                {copy.view}
              </Link>
            </div>
          </div>
        </div>
      </section>
      <section id="citizen-services" className="wrap scroll-mt-16 pb-14 pt-10">
        <h2 className="mb-6 text-[1.8rem] font-bold tracking-tight">
          {copy.heading}
        </h2>
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {modules.map(({ href, title, icon: Icon, color }, index) => (
            <Link
              key={href}
              href={href}
              className="service-card group"
              data-tone={color}
            >
              <span className="module-icon">
                <Icon size={27} strokeWidth={1.9} />
              </span>
              <h3 className="mb-2 mt-5 text-[1.3rem] font-bold tracking-tight">
                {title}
              </h3>
              <p className="mb-6 grow text-[15px] leading-6 text-slate-600">
                {copy.tools[index][0]}
              </p>
              <span className="flex items-center gap-2 text-sm font-semibold text-[var(--tone)]">
                {copy.tools[index][1]}
                <ArrowRight
                  size={17}
                  className="transition-transform group-hover:translate-x-1"
                />
              </span>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
