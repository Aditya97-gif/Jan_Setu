"use client";
import { PhotoInput } from "@/components/shared/photo-input";
import { ModuleHeading } from "@/components/shared/module-heading";
import { useState } from "react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { cn, verdictColor } from "@/lib/utils";

const VERDICT_LABELS: Record<string, { label: string; emoji: string }> = {
  supported: { label: "Supported by Evidence", emoji: "✅" },
  likely_true: { label: "Likely Accurate", emoji: "🟢" },
  unverifiable: { label: "Cannot Verify", emoji: "⚪" },
  likely_false: { label: "Likely Inaccurate", emoji: "🟠" },
  contradicted: { label: "Contradicted by Evidence", emoji: "🔴" },
};

export default function VerifyPage() {
  const [inputText, setInputText] = useState("");
  const [sourceUrl, setSourceUrl] = useState("");
  const [mediaFile, setMediaFile] = useState<File | null>(null);
  const [mode, setMode] = useState<"text" | "media">("text");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [mediaResult, setMediaResult] = useState<Record<
    string,
    unknown
  > | null>(null);
  const [error, setError] = useState("");

  async function verifyText(e: React.FormEvent) {
    e.preventDefault();
    if (!inputText.trim()) {
      setError("Please enter text to verify");
      return;
    }
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const data = await api.truthshield.verifyText({
        text: inputText,
        source_url: sourceUrl || undefined,
      });
      setResult(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Verification failed");
    } finally {
      setLoading(false);
    }
  }

  async function verifyMedia(e: React.FormEvent) {
    e.preventDefault();
    if (!mediaFile) {
      setError("Please select a media file");
      return;
    }
    setLoading(true);
    setError("");
    setMediaResult(null);
    try {
      const fd = new FormData();
      fd.append("file", mediaFile);
      fd.append("media_type", "image");
      const data = await api.truthshield.verifyMedia(fd);
      setMediaResult(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Media analysis failed");
    } finally {
      setLoading(false);
    }
  }

  const verdicts = (result?.verdicts as Array<Record<string, unknown>>) || [];

  return (
    <div className="max-w-3xl mx-auto px-4 py-10">
      <div className="mb-8">
        <ModuleHeading index={3} />
        <div className="mt-2 text-xs text-gray-500 bg-orange-50 rounded-lg px-3 py-2 inline-block">
          Demo analysis uses sample evidence. Verify results with official
          sources.
        </div>
      </div>

      {/* Mode toggle */}
      <div className="flex gap-2 mb-6">
        {(["text", "media"] as const).map((m) => (
          <button
            key={m}
            disabled={loading}
            aria-pressed={mode === m}
            onClick={() => {
              setMode(m);
              setError("");
            }}
            className={cn(
              "px-4 py-2 rounded-lg text-sm font-medium transition-colors",
              mode === m
                ? "bg-teal-700 text-white"
                : "bg-gray-100 text-gray-600 hover:bg-gray-200",
            )}
          >
            {m === "text" ? "Text or claim" : "Image"}
          </button>
        ))}
      </div>

      {mode === "text" && (
        <form
          onSubmit={verifyText}
          className="space-y-4 rounded-2xl border bg-white p-6 shadow-sm"
        >
          <Textarea
            disabled={loading}
            label="Text or Claim to Verify"
            required
            placeholder="Paste a news headline, WhatsApp message, or government claim to verify..."
            value={inputText}
            onChange={(e) => {
              setInputText(e.target.value);
              setResult(null);
            }}
          />
          <div>
            <label
              className="text-sm font-medium text-gray-700"
              htmlFor="source-url"
            >
              Source URL (optional)
            </label>
            <input
              id="source-url"
              value={sourceUrl}
              onChange={(e) => {
                setSourceUrl(e.target.value);
                setResult(null);
              }}
              placeholder="https://..."
              type="url"
              className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          {error && <p className="text-sm text-red-600">{error}</p>}
          <Button type="submit" loading={loading} className="w-full">
            Verify Claim
          </Button>
        </form>
      )}

      {mode === "media" && (
        <form
          onSubmit={verifyMedia}
          className="space-y-4 rounded-2xl border bg-white p-6 shadow-sm"
        >
          <div>
            <label className="text-sm font-medium text-gray-700 block mb-2">
              Upload Image for Analysis
            </label>
            <PhotoInput
              file={mediaFile}
              onChange={(file) => {
                setMediaFile(file);
                setMediaResult(null);
                setError("");
              }}
            />
          </div>
          {error && <p className="text-sm text-red-600">{error}</p>}
          <Button type="submit" loading={loading} className="w-full">
            Analyse Media
          </Button>
        </form>
      )}

      {/* Text verdict results */}
      {mode === "text" && result && !verdicts.length && (
        <p className="mt-6" role="status">
          No verifiable claims found. Try a more specific statement.
        </p>
      )}
      {mode === "text" && verdicts.length > 0 && (
        <div className="mt-8 space-y-4">
          <h2 className="text-lg font-semibold text-gray-900">
            Verification Results — {verdicts.length} claim
            {verdicts.length > 1 ? "s" : ""} analysed
          </h2>
          {verdicts.map((v, i) => {
            const info = VERDICT_LABELS[v.label as string] || {
              label: v.label as string,
              emoji: "❓",
            };
            return (
              <Card
                key={i}
                className={v.abstained ? "border-gray-300" : "border-blue-200"}
              >
                <CardContent className="pt-4 space-y-3">
                  <div className="flex items-center gap-3">
                    <span className="text-2xl">{info.emoji}</span>
                    <div>
                      <span
                        className={cn(
                          "px-3 py-1 rounded-full text-sm font-medium",
                          verdictColor(v.label as string),
                        )}
                      >
                        {info.label}
                      </span>
                      <span className="ml-2 text-xs text-gray-400">
                        Confidence:{" "}
                        {((v.confidence as number) * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                  {Boolean(v.reasoning) && (
                    <p className="text-sm text-gray-700 leading-relaxed">
                      {String(v.reasoning)}
                    </p>
                  )}
                  {(
                    (v.evidence as
                      Array<Record<string, unknown>> | undefined) ?? []
                  ).length > 0 && (
                    <div>
                      <p className="text-xs font-medium text-gray-500 mb-2">
                        Evidence Sources:
                      </p>
                      {(
                        (v.evidence as Array<Record<string, unknown>>) ?? []
                      ).map((e, j) => (
                        <div
                          key={j}
                          className="text-xs bg-gray-50 rounded p-2 mb-1 text-gray-600"
                        >
                          [{String(e.source_type)}] {String(e.excerpt)}
                        </div>
                      ))}
                    </div>
                  )}
                  <div className="border-t pt-2">
                    <p className="text-xs font-medium text-gray-400 mb-1">
                      ⚠️ Limitations:
                    </p>
                    <ul className="space-y-0.5">
                      {((v.limitations as string[] | undefined) ?? []).map(
                        (l, j) => (
                          <li key={j} className="text-xs text-gray-500">
                            • {l}
                          </li>
                        ),
                      )}
                    </ul>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Media analysis results */}
      {mode === "media" && mediaResult && (
        <div className="mt-8">
          <Card>
            <CardHeader>
              <CardTitle>🔍 Media Analysis Report</CardTitle>
              <CardDescription>
                {mediaResult.disclaimer as string}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {(() => {
                const a =
                  (mediaResult.analysis as
                    Record<string, unknown> | undefined) ?? {};
                const info = VERDICT_LABELS[String(a.label ?? "uncertain")] || {
                  label: String(a.label ?? "Uncertain"),
                  emoji: "❓",
                };
                return (
                  <>
                    <div className="flex items-center gap-3">
                      <span className="text-2xl">{info.emoji}</span>
                      <span
                        className={cn(
                          "px-3 py-1 rounded-full text-sm font-medium",
                          verdictColor(String(a.label ?? "")),
                        )}
                      >
                        {info.label}
                      </span>
                      <span className="text-xs text-gray-400">
                        Score: {(Number(a.score ?? 0) * 100).toFixed(0)}%
                        manipulation risk
                      </span>
                    </div>
                    <div>
                      <p className="text-xs font-medium text-gray-500 mb-1">
                        Limitations:
                      </p>
                      {((a.limitations as string[] | undefined) ?? []).map(
                        (l, i) => (
                          <p key={i} className="text-xs text-gray-500">
                            • {l}
                          </p>
                        ),
                      )}
                    </div>
                  </>
                );
              })()}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
