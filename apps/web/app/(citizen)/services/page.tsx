"use client";
import { ModuleHeading } from "@/components/shared/module-heading";
import { useSearchParams } from "next/navigation";
import { GraduationCap, Car, Wheat } from "lucide-react";
import { Suspense, useState, useEffect } from "react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
  CardDescription,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

const SERVICES = [
  {
    id: "scholarship",
    name: "Post-Matric Scholarship",
    icon: GraduationCap,
    category: "Education",
    desc: "Apply for state scholarship for SC/ST/OBC students. Up to ₹50,000/year.",
    mins: 12,
  },
  {
    id: "licence_renewal",
    name: "Driving Licence Renewal",
    icon: Car,
    category: "Transport",
    desc: "Renew your expired or expiring driving licence online in minutes.",
    mins: 8,
  },
  {
    id: "farm_subsidy",
    name: "PM Kisan Farm Subsidy",
    icon: Wheat,
    category: "Agriculture",
    desc: "Apply for direct benefit transfer farm input subsidy.",
    mins: 15,
  },
];

const PROFILE_FIELDS: Record<
  string,
  Array<{ key: string; label: string; type: string }>
> = {
  scholarship: [
    { key: "full_name", label: "Full Name", type: "text" },
    { key: "dob", label: "Date of Birth", type: "date" },
    { key: "category", label: "Category (SC/ST/OBC)", type: "text" },
    { key: "annual_income", label: "Annual Income (₹)", type: "number" },
    { key: "marks_percent", label: "Marks %", type: "number" },
    { key: "bank_account", label: "Bank Account Number", type: "text" },
    { key: "ifsc_code", label: "IFSC Code", type: "text" },
    { key: "mobile", label: "Mobile Number", type: "tel" },
  ],
  licence_renewal: [
    { key: "licence_number", label: "Licence Number", type: "text" },
    { key: "full_name", label: "Full Name", type: "text" },
    { key: "dob", label: "Date of Birth", type: "date" },
    { key: "mobile", label: "Mobile Number", type: "tel" },
    { key: "address", label: "Current Address", type: "text" },
  ],
  farm_subsidy: [
    { key: "farmer_name", label: "Farmer Name", type: "text" },
    { key: "aadhaar", label: "Aadhaar Number", type: "text" },
    { key: "land_area_acres", label: "Land Area (acres)", type: "number" },
    { key: "crop_type", label: "Crop Type", type: "text" },
    { key: "district", label: "District", type: "text" },
    { key: "village", label: "Village", type: "text" },
    { key: "bank_account", label: "Bank Account", type: "text" },
    { key: "ifsc_code", label: "IFSC Code", type: "text" },
  ],
};

type ViewState = "list" | "form" | "running" | "confirm" | "done";

export default function ServicesPage() {
  return (
    <Suspense fallback={<p className="p-10">Loading services…</p>}>
      <ServiceFlow />
    </Suspense>
  );
}

function ServiceFlow() {
  const requested = useSearchParams().get("service");
  const initial = SERVICES.find((s) => s.id === requested)?.id ?? "";
  const [view, setView] = useState<ViewState>(initial ? "form" : "list");
  const [selectedSvc, setSelectedSvc] = useState(initial);
  const [profile, setProfile] = useState<Record<string, string>>({});
  const [consent, setConsent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [runData, setRunData] = useState<Record<string, unknown> | null>(null);
  const [steps, setSteps] = useState<Array<Record<string, unknown>>>([]);
  const [error, setError] = useState("");

  async function startRun(e: React.FormEvent) {
    e.preventDefault();
    if (!consent) {
      setError("You must give consent to proceed");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const data = await api.servicebot.createRun({
        service_id: selectedSvc,
        profile,
        consent_given: true,
        mock: true,
      });
      setRunData(data);
      if (data.steps_completed)
        setSteps(data.steps_completed as Array<Record<string, unknown>>);
      if (data.status === "paused_waiting_human") {
        setView("confirm");
      } else if (data.status === "complete") {
        setView("done");
      } else {
        setView("running");
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Failed to start run");
    } finally {
      setLoading(false);
    }
  }

  async function confirmHuman(confirmed: boolean) {
    if (!runData?.run_id) return;
    setError("");
    setLoading(true);
    try {
      const data = await api.servicebot.confirmHuman(
        runData.run_id as string,
        confirmed,
      );
      setProfile({});
      setConsent(false);
      if (!confirmed) {
        setView("list");
        return;
      }
      setRunData((d) => ({ ...d, ...data }));
      setView("done");
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Confirmation failed");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (view !== "running" || !runData?.run_id) return;
    const runId = String(runData.run_id);
    const es = new EventSource(api.servicebot.streamUrl(runId));
    es.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data) as Record<string, unknown>;
        if (msg.event === "gate_required") {
          setRunData((d) => ({
            ...d,
            status: "paused_waiting_human",
            human_prompt: msg.prompt,
          }));
          setView("confirm");
          es.close();
        } else if (msg.event === "complete") {
          setRunData((d) => ({
            ...d,
            status: "complete",
            ref_number: msg.ref_number,
          }));
          setView("done");
          es.close();
        } else if (msg.step_id) {
          setSteps((prev) => [...prev, msg]);
        }
      } catch {
        // ignore non-JSON events
      }
    };
    es.onerror = () => {
      es.close();
      setError("Service interrupted. Please try again.");
      setView("form");
    };
    return () => es.close();
  }, [view, runData?.run_id]);

  const fields = selectedSvc ? PROFILE_FIELDS[selectedSvc] || [] : [];

  if (view === "list")
    return (
      <div className="max-w-4xl mx-auto px-4 py-10">
        <div className="mb-8">
          <ModuleHeading index={2} />
          <div className="mt-2 text-xs text-orange-600 bg-orange-50 rounded-lg px-3 py-2 inline-block">
            Practice with a demo portal. No application is sent to the
            government.
          </div>
        </div>
        <div className="grid md:grid-cols-3 gap-4">
          {SERVICES.map((s) => (
            <button
              type="button"
              key={s.id}
              className="rounded-xl border bg-white text-left shadow-sm transition-shadow hover:shadow-md"
              onClick={() => {
                setError("");
                setSelectedSvc(s.id);
                setProfile({});
                setConsent(false);
                setView("form");
              }}
            >
              <CardContent className="pt-6">
                <s.icon className="mb-4 text-teal-700" size={32} />
                <Badge variant="outline" className="mb-2">
                  {s.category}
                </Badge>
                <CardTitle className="text-base mb-1">{s.name}</CardTitle>
                <p className="text-sm text-gray-500 mb-3">{s.desc}</p>
                <p className="text-xs text-gray-400">About {s.mins} minutes</p>
              </CardContent>
            </button>
          ))}
        </div>
      </div>
    );

  if (view === "form")
    return (
      <div className="max-w-2xl mx-auto px-4 py-10">
        <Button
          variant="outline"
          size="sm"
          onClick={() => setView("list")}
          className="mb-6"
        >
          ← Back
        </Button>
        <h1 className="text-2xl font-bold mb-6">
          {SERVICES.find((s) => s.id === selectedSvc)?.name}
        </h1>
        <Card>
          <CardHeader>
            <CardTitle>Your Details</CardTitle>
            <CardDescription>
              Demo only. Enter fictional details. Your entries are sent to the
              local test portal.
            </CardDescription>
          </CardHeader>
          <form className="space-y-3 p-6" onSubmit={startRun}>
            {fields.map((f) => (
              <Input
                required
                disabled={loading}
                key={f.key}
                label={f.label}
                type={f.type}
                min={f.type === "number" ? 0 : undefined}
                step={f.type === "number" ? "any" : undefined}
                value={profile[f.key] || ""}
                onChange={(e) =>
                  setProfile((p) => ({ ...p, [f.key]: e.target.value }))
                }
              />
            ))}
            <label className="flex items-start gap-3 mt-4 cursor-pointer">
              <input
                type="checkbox"
                checked={consent}
                onChange={(e) => setConsent(e.target.checked)}
                className="mt-1 rounded border-gray-300"
              />
              <span className="text-sm text-gray-600">
                I consent to ServiceBot using these details in the demo portal.
                I understand I will be asked to review and confirm before final
                submission.
              </span>
            </label>
            {error && <p className="text-sm text-red-600">{error}</p>}
            <Button
              type="submit"
              loading={loading}
              disabled={!consent}
              className="w-full"
            >
              Start ServiceBot →
            </Button>
          </form>
        </Card>
      </div>
    );

  if (view === "running" || view === "confirm")
    return (
      <div className="max-w-2xl mx-auto px-4 py-10">
        <h1 className="text-2xl font-bold mb-6">ServiceBot progress</h1>
        <details
          className="mb-6 rounded-xl border bg-white p-4"
          open={view === "running"}
        >
          <summary className="cursor-pointer font-semibold">
            Application steps ({steps.length})
          </summary>
          <div className="mt-3 space-y-2 break-words">
            {steps.map((s, i) => (
              <div
                key={i}
                className={`flex items-center gap-3 p-3 rounded-lg text-sm ${
                  s.status === "done"
                    ? "bg-green-50"
                    : s.status === "waiting_human"
                      ? "bg-orange-50"
                      : "bg-gray-50"
                }`}
              >
                <span>
                  {s.status === "done"
                    ? "✅"
                    : s.status === "waiting_human"
                      ? "⏸️"
                      : "⏳"}
                </span>
                <span className="text-gray-700">{s.message as string}</span>
              </div>
            ))}
          </div>
        </details>
        {view === "confirm" && runData && (
          <Card className="border-orange-300">
            <CardHeader>
              <CardTitle>Review demo application</CardTitle>
            </CardHeader>
            <CardContent>
              <dl className="mb-4 space-y-2 text-sm">
                {fields.map((f) => (
                  <div
                    key={f.key}
                    className="flex flex-wrap justify-between gap-2"
                  >
                    <dt>{f.label}</dt>
                    <dd className="break-all font-semibold">
                      {profile[f.key]}
                    </dd>
                  </div>
                ))}
              </dl>
              <p className="mb-4 text-sm text-gray-600">
                Confirm to finish this simulation. No real application or
                payment will be made.
              </p>
              {error && <p className="text-sm text-red-600 mb-3">{error}</p>}
              <div className="flex gap-3">
                <Button
                  onClick={() => confirmHuman(true)}
                  loading={loading}
                  className="flex-1"
                >
                  Confirm demo
                </Button>
                <Button
                  variant="outline"
                  disabled={loading}
                  onClick={() => confirmHuman(false)}
                  className="flex-1"
                >
                  Cancel
                </Button>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    );

  if (view === "done")
    return (
      <div className="max-w-2xl mx-auto px-4 py-10">
        <Card className="border-green-300">
          <CardContent className="pt-6 text-center">
            <div className="text-5xl mb-4">🎉</div>
            <h2 className="text-2xl font-bold text-green-700 mb-2">
              Demo application complete
            </h2>
            {Boolean(runData?.ref_number) && (
              <p className="text-gray-600 mb-4">
                Reference Number:{" "}
                <strong className="font-mono">
                  {String(runData?.ref_number)}
                </strong>
              </p>
            )}
            <Button
              onClick={() => {
                setView("list");
                setRunData(null);
                setSteps([]);
              }}
              className="mt-4"
            >
              Back to Services
            </Button>
          </CardContent>
        </Card>
      </div>
    );

  return null;
}
