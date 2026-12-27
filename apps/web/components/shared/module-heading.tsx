import { modules } from "@/lib/modules";
import { home } from "@/messages/home";
import { useLanguage } from "./language-switcher";

export function ModuleHeading({ index }: { index: 0 | 1 | 2 | 3 }) {
  const { lang } = useLanguage();
  const { title, icon: Icon, color } = modules[index];
  return (
    <div className="mb-6 flex items-center gap-4" data-tone={color}>
      <span className="module-icon">
        <Icon size={28} />
      </span>
      <div>
        <h1 className="text-3xl font-bold tracking-tight">{title}</h1>
        <p lang={lang} className="mt-1 text-sm text-slate-600">
          {home[lang].tools[index][0]}
        </p>
      </div>
    </div>
  );
}
