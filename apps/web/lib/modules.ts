import { Bot, FileSearch, MapPin, ShieldCheck } from "lucide-react";

export const modules = [
  { title: "PolicyLens", href: "/policylens", icon: FileSearch, color: "blue" },
  { title: "FixMyCity", href: "/report", icon: MapPin, color: "green" },
  { title: "ServiceBot", href: "/services", icon: Bot, color: "violet" },
  { title: "TruthShield", href: "/verify", icon: ShieldCheck, color: "orange" },
] as const;
