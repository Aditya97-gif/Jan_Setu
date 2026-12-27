"use client";
import { ModuleHeading } from "@/components/shared/module-heading";
import { useState, useRef } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

import { languages, useLanguage } from "@/components/shared/language-switcher";

type Step = "upload" | "explain";
const LANG_OPTIONS = Object.entries(languages).map(([code, label]) => ({
  code,
  label,
}));

export default function PolicyLensPage() {
  const [step, setStep] = useState<Step>("upload");
  const { lang, change } = useLanguage();
  const [loading, setLoading] = useState(false);
  const [docId, setDocId] = useState<string | null>(null);
  const [explainer, setExplainer] = useState<Record<string, unknown> | null>(
    null,
  );
  const [eligResult, setEligResult] = useState<Record<string, unknown> | null>(
    null,
  );
  const [qaAnswer, setQaAnswer] = useState<Record<string, unknown> | null>(
    null,
  );
  const [question, setQuestion] = useState("");
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [inputText, setInputText] = useState("");
  const [inputUrl, setInputUrl] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const fd = new FormData();
      if (
        [fileRef.current?.files?.[0], inputText.trim(), inputUrl.trim()].filter(
          Boolean,
        ).length > 1
      ) {
        setError("Please use only one of the three input options.");
        return;
      }
      if (fileRef.current?.files?.[0]) {
        fd.append("file", fileRef.current.files[0]);
      } else if (inputUrl) {
        fd.append("url", inputUrl);
      } else if (inputText.trim()) {
        fd.append("text", inputText);
      } else {
        setError("Please provide a file, URL, or paste text.");
        return;
      }
      fd.append("language", lang);
      fd.append("doc_type", "scheme");

      const data = await api.policylens.upload(fd);
      setDocId(data.id);

      const expl = await api.policylens.getExplainer(data.id, lang);
      setExplainer(expl);
      setStep("explain");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleEligibility(e: React.FormEvent) {
    e.preventDefault();
    if (!docId) return;
    setLoading(true);
    setError("");
    try {
      const result = await api.policylens.evaluate(docId, answers);
      setEligResult(result);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Eligibility check failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleQA(e: React.FormEvent) {
    e.preventDefault();
    if (!docId || !question) return;
    setLoading(true);
    setError("");
    try {
      const result = await api.policylens.ask(docId, question, lang);
      setQaAnswer(result);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Q&A failed");
    } finally {
      setLoading(false);
    }
  }

  const content =
    (explainer?.content as Record<string, unknown> | undefined) ?? undefined;
  const eligCriteria =
    (content?.eligibility_criteria as Array<Record<string, unknown>>) || [];
  const benefits = (content?.benefits as Array<Record<string, string>>) || [];
  const docsRequired = (content?.documents_required as string[]) || [];
  const qaSources = (qaAnswer?.sources as Array<Record<string, unknown>>) || [];
  const eligReasons = (eligResult?.reasons as string[]) || [];
  const isEligible = Boolean(eligResult?.eligible);

  return (
    <div className="max-w-4xl mx-auto px-4 py-10">
      <div className="mb-8">
        <ModuleHeading index={0} />
        {step === "upload" && (
          <div
            className="flex flex-wrap gap-2 mt-3"
            role="group"
            aria-label="Select language"
          >
            {LANG_OPTIONS.map((l) => (
              <button
                disabled={loading}
                key={l.code}
                type="button"
                onClick={() => change(l.code as keyof typeof languages)}
                aria-pressed={lang === l.code}
                className={`px-3 py-1 text-sm rounded-full border transition-colors ${
                  lang === l.code
                    ? "bg-teal-700 text-white border-teal-700"
                    : "border-gray-300 text-gray-600 hover:bg-gray-50"
                }`}
              >
                {l.label}
              </button>
            ))}
          </div>
        )}
      </div>

      {step === "upload" && (
        <Card>
          <CardHeader>
            <CardTitle>Upload a Government Document</CardTitle>
            <CardDescription>
              Demo mode uses a sample scholarship. Links are saved as references
              only.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleUpload} className="space-y-4">
              <div>
                <label
                  htmlFor="policy-file"
                  className="text-sm font-medium text-gray-700"
                >
                  Upload File (PDF / Image)
                </label>
                <input
                  id="policy-file"
                  ref={fileRef}
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,.txt"
                  className="mt-1 block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100"
                />
              </div>
              <div className="flex items-center gap-3 text-sm text-gray-400">
                <div className="flex-1 h-px bg-gray-200" />
                <span>OR</span>
                <div className="flex-1 h-px bg-gray-200" />
              </div>
              <Input
                label="Document URL (reference only)"
                type="url"
                placeholder="https://..."
                value={inputUrl}
                onChange={(e) => setInputUrl(e.target.value)}
              />
              <div className="flex items-center gap-3 text-sm text-gray-400">
                <div className="flex-1 h-px bg-gray-200" />
                <span>OR</span>
                <div className="flex-1 h-px bg-gray-200" />
              </div>
              <Textarea
                label="Paste Text"
                placeholder="Paste the notification text here..."
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
              />
              {error && (
                <p role="alert" className="text-sm text-red-600">
                  {error}
                </p>
              )}
              <Button type="submit" loading={loading} className="w-full">
                Analyse Document
              </Button>
            </form>
          </CardContent>
        </Card>
      )}

      {step === "explain" && explainer && (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Sample policy explanation</CardTitle>
              <div className="flex gap-2 mt-1">
                <Badge variant="success">Processed</Badge>
                <Badge variant="outline">
                  {String(explainer.language || lang).toUpperCase()}
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <h3 className="font-medium text-gray-700 mb-1">Summary</h3>
                <p className="text-gray-600 text-sm leading-relaxed">
                  {(content?.summary_plain as string) ||
                    "Summary not available"}
                </p>
              </div>
              {benefits.length > 0 && (
                <div>
                  <h3 className="font-medium text-gray-700 mb-1">Benefits</h3>
                  <ul className="space-y-1">
                    {benefits.map((b, i) => (
                      <li
                        key={i}
                        className="text-sm text-gray-600 flex items-start gap-2"
                      >
                        <span className="text-green-500 mt-0.5">•</span>{" "}
                        {b.text}
                        {Boolean(b.amount) && (
                          <Badge variant="success" className="ml-auto">
                            ₹{b.amount}
                          </Badge>
                        )}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              {docsRequired.length > 0 && (
                <div>
                  <h3 className="font-medium text-gray-700 mb-1">
                    Documents Required
                  </h3>
                  <div className="flex flex-wrap gap-2">
                    {docsRequired.map((d) => (
                      <Badge key={d} variant="outline">
                        {d}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
              <p className="text-xs text-gray-400">
                AI-generated — verify with official notification sources.
              </p>
            </CardContent>
          </Card>

          {eligCriteria.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Check Your Eligibility</CardTitle>
                <CardDescription>
                  Answer a few questions to see if you qualify
                </CardDescription>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleEligibility} className="space-y-3">
                  {eligCriteria.map((crit) => {
                    const fieldKey = String(crit.field || "");
                    const placeholder =
                      crit.operator === "in" && Array.isArray(crit.value)
                        ? `e.g. ${(crit.value as string[]).join(" / ")}`
                        : `e.g. ${String(crit.value ?? "")}`;
                    return (
                      <Input
                        key={fieldKey}
                        required
                        type={
                          typeof crit.value === "number" ? "number" : "text"
                        }
                        min={0}
                        label={(crit.label as string) || fieldKey}
                        placeholder={placeholder}
                        value={answers[fieldKey] || ""}
                        onChange={(e) => {
                          const value = e.target.value;
                          setEligResult(null);
                          setAnswers((a) => ({
                            ...a,
                            [fieldKey]:
                              fieldKey === "category"
                                ? value.toUpperCase()
                                : value,
                          }));
                        }}
                      />
                    );
                  })}
                  <Button type="submit" loading={loading} className="w-full">
                    Check Eligibility
                  </Button>
                </form>
              </CardContent>
            </Card>
          )}

          {eligResult && (
            <Card
              className={isEligible ? "border-green-300" : "border-red-300"}
            >
              <CardContent className="pt-4">
                <div className="flex flex-wrap items-center gap-3">
                  <span className="text-3xl">{isEligible ? "✅" : "❌"}</span>
                  <div>
                    <p className="font-semibold text-lg">
                      {isEligible
                        ? "You appear to be eligible!"
                        : "You may not qualify"}
                    </p>
                    <p className="text-sm text-gray-500">
                      Score:{" "}
                      {((Number(eligResult.score) || 0) * 100).toFixed(0)}%
                    </p>
                  </div>
                  {isEligible && (
                    <Link
                      href="/services?service=scholarship"
                      className="ml-auto px-4 py-2 bg-green-600 text-white rounded-lg text-sm font-medium hover:bg-green-700"
                    >
                      Apply with ServiceBot →
                    </Link>
                  )}
                </div>
                {eligReasons.length > 0 && (
                  <ul className="mt-3 space-y-1">
                    {eligReasons.map((r, i) => (
                      <li key={i} className="text-sm text-gray-600">
                        • {r}
                      </li>
                    ))}
                  </ul>
                )}
              </CardContent>
            </Card>
          )}

          <Card>
            <CardHeader>
              <CardTitle>Ask a Question</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleQA} className="flex gap-2">
                <input
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  aria-label="Ask a question about this policy"
                  placeholder="e.g. What is the income limit?"
                  className="min-w-0 flex-1 rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
                <Button type="submit" loading={loading} size="md">
                  Ask
                </Button>
              </form>
              {qaAnswer && (
                <div className="mt-4 p-4 bg-blue-50 rounded-lg">
                  <p className="text-sm text-gray-800">
                    {(qaAnswer.answer as Record<string, string>)?.answer ||
                      String(qaAnswer.answer || "")}
                  </p>
                  {qaSources.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1">
                      {qaSources.map((s, i) => (
                        <Badge key={i} variant="outline" className="text-xs">
                          Source {String(s.index ?? i + 1)}
                        </Badge>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </CardContent>
          </Card>

          {error && (
            <p role="alert" className="text-red-700">
              {error}
            </p>
          )}
          <Button
            variant="outline"
            disabled={loading}
            onClick={() => {
              setStep("upload");
              setInputText("");
              setInputUrl("");
              setError("");
              setQuestion("");
              setAnswers({});
              setQaAnswer(null);
              setEligResult(null);
            }}
            className="w-full"
          >
            ← Upload Another Document
          </Button>
        </div>
      )}
    </div>
  );
}
