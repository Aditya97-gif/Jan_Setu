import { cn } from "@/lib/utils";

interface BadgeProps {
  children: React.ReactNode;
  variant?: "default" | "outline" | "success" | "warning" | "destructive" | "secondary";
  className?: string;
}

const variants = {
  default: "bg-blue-600 text-white",
  outline: "border border-gray-300 text-gray-700 bg-white",
  success: "bg-green-100 text-green-800",
  warning: "bg-orange-100 text-orange-800",
  destructive: "bg-red-100 text-red-800",
  secondary: "bg-gray-100 text-gray-700",
};

export function Badge({ children, variant = "default", className }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
        variants[variant],
        className,
      )}
    >
      {children}
    </span>
  );
}
