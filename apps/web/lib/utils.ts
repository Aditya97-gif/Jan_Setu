import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function severityColor(score: number): string {
  if (score >= 80) return "text-red-600";
  if (score >= 55) return "text-orange-700";
  if (score >= 30) return "text-yellow-700";
  return "text-green-600";
}

export function verdictColor(label: string): string {
  const map: Record<string, string> = {
    supported: "bg-green-100 text-green-800",
    likely_true: "bg-emerald-100 text-emerald-800",
    unverifiable: "bg-gray-100 text-gray-700",
    likely_false: "bg-orange-100 text-orange-800",
    contradicted: "bg-red-100 text-red-800",
  };
  return map[label] || "bg-gray-100 text-gray-700";
}
