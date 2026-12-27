"use client";

import { ChevronDown, Globe2 } from "lucide-react";
import { createContext, useContext, useSyncExternalStore } from "react";

export const languages = {
  en: "English",
  hi: "हिन्दी",
  bn: "বাংলা",
  ta: "தமிழ்",
  te: "తెలుగు",
  mr: "मराठी",
};
export type Language = keyof typeof languages;
const LanguageContext = createContext<{
  lang: Language;
  change: (lang: Language) => void;
}>({
  lang: "en",
  change: () => {},
});

function subscribe(update: () => void) {
  window.addEventListener("storage", update);
  window.addEventListener("jan-language", update);
  return () => {
    window.removeEventListener("storage", update);
    window.removeEventListener("jan-language", update);
  };
}

function preference(): Language {
  const pref = localStorage.getItem("jan-language");
  return pref && Object.hasOwn(languages, pref) ? (pref as Language) : "en";
}

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const lang = useSyncExternalStore(
    subscribe,
    preference,
    (): Language => "en",
  );
  function change(code: Language) {
    localStorage.setItem("jan-language", code);
    window.dispatchEvent(new Event("jan-language"));
  }
  return (
    <LanguageContext.Provider value={{ lang, change }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  return useContext(LanguageContext);
}

export function LanguageSwitcher() {
  const { lang, change } = useLanguage();
  return (
    <label className="relative flex cursor-pointer items-center gap-1.5 text-sm font-medium text-slate-700">
      <Globe2 size={18} aria-hidden />
      <span className="hidden sm:inline">{languages[lang]}</span>
      <span className="uppercase sm:hidden">{lang}</span>
      <ChevronDown size={14} aria-hidden />
      <select
        value={lang}
        onChange={(e) => change(e.target.value as Language)}
        aria-label="Homepage and policy language"
        className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
      >
        {Object.entries(languages).map(([code, label]) => (
          <option key={code} value={code}>
            {label}
          </option>
        ))}
      </select>
    </label>
  );
}
