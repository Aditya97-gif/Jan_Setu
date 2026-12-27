import Link from "next/link";
import { ChartColumn, ClipboardList } from "lucide-react";
import { modules } from "@/lib/modules";
import { home } from "@/messages/home";

export default function AdminPage() {
  const links = [
    {
      title: "Officer queue",
      desc: "Review active tickets by severity.",
      icon: ClipboardList,
      href: "/queue",
    },
    {
      title: "Public dashboard",
      desc: "Check status counts and export reports.",
      icon: ChartColumn,
      href: "/dashboard",
    },
    ...modules.map((item, index) => ({
      ...item,
      desc: home.en.tools[index][0],
    })),
  ];
  return (
    <div className="wrap py-10">
      <h1 className="mb-6 text-3xl font-bold tracking-tight">
        Admin dashboard
      </h1>
      <div className="grid gap-6 md:grid-cols-3">
        {links.map(({ title, desc, href, icon: Icon }) => (
          <Link
            key={href}
            href={href}
            className="service-card"
            data-tone="green"
          >
            <Icon className="text-teal-700" />
            <h2 className="mt-4 text-lg font-semibold">{title}</h2>
            <p className="mt-1 text-sm text-slate-600">{desc}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
