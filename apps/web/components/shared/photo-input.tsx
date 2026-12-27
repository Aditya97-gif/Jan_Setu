import Image from "next/image";
import { useEffect, useRef, useState } from "react";
import { ImagePlus, X } from "lucide-react";

export function PhotoInput({
  file,
  onChange,
}: {
  file: File | null;
  onChange: (file: File | null) => void;
}) {
  const ref = useRef<HTMLInputElement>(null);
  const [preview, setPreview] = useState("");
  const [error, setError] = useState("");
  useEffect(
    () => () => {
      if (preview) URL.revokeObjectURL(preview);
    },
    [preview],
  );

  function select(next: File | null) {
    const invalid =
      next &&
      (!["image/jpeg", "image/png"].includes(next.type) ||
        !next.size ||
        next.size > 10 * 1024 * 1024);
    setError(invalid ? "Choose a JPG or PNG file up to 10 MB." : "");
    if (invalid) next = null;
    setPreview(next ? URL.createObjectURL(next) : "");
    onChange(next);
    if (ref.current) ref.current.value = "";
  }

  return (
    <div className="relative">
      <button
        type="button"
        className="flex w-full flex-col items-center gap-2 rounded-xl border-2 border-dashed bg-slate-50 px-4 py-6 text-sm hover:border-teal-600"
        onClick={() => ref.current?.click()}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          select(e.dataTransfer.files[0] ?? null);
        }}
      >
        {file && preview ? (
          <>
            <Image
              unoptimized
              src={preview}
              alt="Selected photo"
              width={400}
              height={200}
              className="max-h-44 object-contain"
            />
            <span className="max-w-full truncate">{file.name}</span>
          </>
        ) : (
          <>
            <ImagePlus className="text-teal-700" size={28} />
            <span>Choose a photo or drag it here</span>
            <span className="text-xs text-slate-500">
              JPG or PNG up to 10 MB
            </span>
          </>
        )}
      </button>
      {file && (
        <button
          className="absolute right-2 top-2 rounded-full border bg-white p-2"
          type="button"
          aria-label="Remove photo"
          onClick={() => select(null)}
        >
          <X size={16} />
        </button>
      )}
      <input
        hidden
        type="file"
        ref={ref}
        accept="image/jpeg,image/png"
        onChange={(e) => select(e.target.files?.[0] ?? null)}
      />
      {error && (
        <p role="alert" className="mt-2 text-sm text-red-700">
          {error}
        </p>
      )}
    </div>
  );
}
