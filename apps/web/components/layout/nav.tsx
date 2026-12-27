import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X } from "lucide-react";
import { useState } from "react";
import { modules } from "@/lib/modules";
import { home } from "@/messages/home";
import { useLanguage } from "../shared/language-switcher";

export function Nav() {
  const copy = home[useLanguage().lang];
  const [open, setOpen] = useState(false);
  const path = usePathname();
  const links = [
    { title: copy.home, href: "/" },
    ...modules,
    { title: copy.dashboard, href: "/dashboard" },
  ];
  return (
    <div
      className="navigation"
      onKeyDown={(e) => {
        if (e.key === "Escape") setOpen(false);
      }}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false);
      }}
    >
      <button
        className="menu-toggle"
        aria-label="Menu"
        aria-expanded={open}
        aria-controls="navigation"
        onClick={() => setOpen(!open)}
      >
        {open ? <X /> : <Menu />}
      </button>
      <nav id="navigation" aria-label="Main" data-open={open}>
        {links.map(({ href, title }) => (
          <Link
            key={href}
            href={href}
            aria-current={path === href ? "page" : undefined}
            onClick={() => setOpen(false)}
          >
            {title}
          </Link>
        ))}
      </nav>
    </div>
  );
}
