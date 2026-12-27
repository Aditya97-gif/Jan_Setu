import { cn } from "@/lib/utils";
import React from "react";

interface TextareaProps extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  error?: string;
}

export function Textarea({
  label,
  error,
  className,
  id,
  ...props
}: TextareaProps) {
  const textareaId = id || label?.toLowerCase().replace(/\s+/g, "-");
  return (
    <div className="flex flex-col gap-1">
      {label && (
        <label
          htmlFor={textareaId}
          className="text-sm font-medium text-gray-700"
        >
          {label}
          {props.required && <span className="text-red-500 ml-1">*</span>}
        </label>
      )}
      <textarea
        id={textareaId}
        {...props}
        className={cn(
          "min-w-0 bg-white rounded-lg border border-gray-300 px-3 py-2.5 text-base sm:text-sm resize-y min-h-[100px]",
          "focus:outline-none focus:ring-2 focus:ring-teal-500 focus:border-transparent",
          "disabled:bg-gray-50 disabled:cursor-not-allowed",
          error && "border-red-500",
          className,
        )}
      />
      {error && <p className="text-xs text-red-600">{error}</p>}
    </div>
  );
}
