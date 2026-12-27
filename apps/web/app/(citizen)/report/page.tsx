"use client";
import { PhotoInput } from "@/components/shared/photo-input";
import { ModuleHeading } from "@/components/shared/module-heading";
import {
  CircleDot,
  Trash2,
  Lightbulb,
  Droplets,
  Waves,
  TreePine,
  Volume2,
  Construction,
  CircleHelp,
} from "lucide-react";
import { useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

const CATEGORIES = [
  { id: "pothole", label: "Pothole", icon: CircleDot },
  { id: "garbage", label: "Garbage", icon: Trash2 },
  { id: "streetlight", label: "Streetlight", icon: Lightbulb },
  { id: "water_leakage", label: "Water Leakage", icon: Droplets },
  { id: "open_drain", label: "Open Drain", icon: Waves },
  { id: "tree_hazard", label: "Tree Hazard", icon: TreePine },
  { id: "noise", label: "Noise", icon: Volume2 },
  { id: "encroachment", label: "Encroachment", icon: Construction },
  { id: "other", label: "Other", icon: CircleHelp },
];

function severityBadge(s: number) {
  if (s >= 80) return <Badge variant="destructive">Critical ({s})</Badge>;
  if (s >= 55) return <Badge variant="warning">High ({s})</Badge>;
  if (s < 30) return <Badge variant="secondary">Low ({s})</Badge>;
  return <Badge variant="secondary">Medium ({s})</Badge>;
}

export default function ReportPage() {
  const [category, setCategory] = useState("");
  const [description, setDescription] = useState("");
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [locLoading, setLocLoading] = useState(false);
  const [ticket, setTicket] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState("");

  const getLocation = () => {
    setError("");
    if (!navigator.geolocation) {
      setError("Enter coordinates manually on this device.");
      return;
    }
    setLocLoading(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLat(pos.coords.latitude.toFixed(6));
        setLon(pos.coords.longitude.toFixed(6));
        setLocLoading(false);
      },
      () => {
        setError("Location access denied. Please enter coordinates manually.");
        setLocLoading(false);
      },
      { timeout: 12000 },
    );
  };

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!description.trim()) {
      setError("Please describe the issue.");
      return;
    }
    if (!lat || !lon) {
      setError("Location is required");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const fd = new FormData();
      fd.append("description", description);
      fd.append("lat", lat);
      fd.append("lon", lon);
      if (category) fd.append("category", category);
      if (imageFile) fd.append("image", imageFile);

      const data = await api.fixmycity.createReport(fd);
      setTicket(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Submission failed");
    } finally {
      setLoading(false);
    }
  }

  if (ticket) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-10">
        <Card className="border-green-300">
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="text-4xl">✅</div>
              <div>
                <CardTitle>Report Submitted!</CardTitle>
                <p className="text-sm text-gray-500 mt-1">
                  <Link
                    className="text-teal-700 underline"
                    href={`/ticket/${ticket.id}`}
                  >
                    Track ticket {String(ticket.id).slice(0, 8).toUpperCase()}
                  </Link>
                </p>
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div className="bg-gray-50 rounded-lg p-3">
                <p className="text-gray-500">Category</p>
                <p className="font-medium capitalize">
                  {String(ticket.category).replaceAll("_", " ")}
                </p>
              </div>
              <div className="bg-gray-50 rounded-lg p-3">
                <p className="text-gray-500">Severity</p>
                {severityBadge(ticket.severity as number)}
              </div>
              <div className="bg-gray-50 rounded-lg p-3">
                <p className="text-gray-500">Authority</p>
                <p className="font-medium">{ticket.authority as string}</p>
              </div>
              <div className="bg-gray-50 rounded-lg p-3">
                <p className="text-gray-500">SLA</p>
                <p className="font-medium">
                  {ticket.sla_hours as number}h response
                </p>
              </div>
            </div>
            {Boolean(ticket.duplicate_of) && (
              <div className="text-sm text-orange-600 bg-orange-50 rounded-lg p-3">
                ⚠️ Similar issue already reported nearby (#
                {String(ticket.duplicate_of).slice(0, 8)})
              </div>
            )}
            {Boolean(ticket.authenticity_check) && (
              <div className="text-sm bg-blue-50 rounded-lg p-3">
                📸 Demo image analysis:{" "}
                <Badge
                  variant={
                    (ticket.authenticity_check as Record<string, string>)
                      .label === "likely_authentic"
                      ? "success"
                      : "secondary"
                  }
                >
                  {(ticket.authenticity_check as Record<string, string>).label}
                </Badge>
              </div>
            )}
            <div className="flex gap-2 pt-2">
              <Button
                variant="outline"
                onClick={() => {
                  setTicket(null);
                  setCategory("");
                  setDescription("");
                  setLat("");
                  setLon("");
                  setImageFile(null);
                }}
                className="flex-1"
              >
                Report Another Issue
              </Button>
              <Link
                href="/dashboard"
                className="flex-1 inline-flex items-center justify-center px-4 py-2 bg-teal-700 text-white rounded-lg text-sm font-medium hover:bg-teal-800"
              >
                View Dashboard
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto px-4 py-10">
      <div className="mb-8">
        <ModuleHeading index={1} />
      </div>

      <form onSubmit={handleSubmit} className="space-y-5">
        {/* Photo upload */}
        <Card>
          <CardContent className="pt-4">
            <label className="text-sm font-medium text-gray-700 block mb-2">
              Photo (optional)
            </label>
            <PhotoInput file={imageFile} onChange={setImageFile} />
          </CardContent>
        </Card>

        {/* Category */}
        <Card>
          <CardContent className="pt-4">
            <label className="text-sm font-medium text-gray-700 block mb-2">
              Issue Category
            </label>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
              {CATEGORIES.map((c) => (
                <button
                  key={c.id}
                  aria-pressed={category === c.id}
                  type="button"
                  onClick={() => setCategory(c.id)}
                  className={cn(
                    "flex flex-col items-center gap-1 p-2 rounded-xl border text-xs transition-colors",
                    category === c.id
                      ? "border-blue-500 bg-blue-50 text-blue-700"
                      : "border-gray-200 hover:bg-gray-50",
                  )}
                >
                  <c.icon size={21} />
                  <span>{c.label}</span>
                </button>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Description */}
        <Textarea
          label="Description"
          required
          placeholder="Describe the issue... (e.g. Large pothole on MG Road near bus stop)"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />

        {/* Location */}
        <Card>
          <CardContent className="pt-4 space-y-3">
            <div className="flex items-center justify-between">
              <label className="text-sm font-medium text-gray-700">
                Location <span className="text-red-500">*</span>
              </label>
              <Button
                type="button"
                variant="outline"
                size="sm"
                loading={locLoading}
                onClick={getLocation}
              >
                Use My Location
              </Button>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label htmlFor="latitude" className="text-xs text-gray-500">
                  Latitude
                </label>
                <input
                  id="latitude"
                  type="number"
                  min={-90}
                  max={90}
                  step="any"
                  value={lat}
                  onChange={(e) => setLat(e.target.value)}
                  required
                  placeholder="12.9716"
                  className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label htmlFor="longitude" className="text-xs text-gray-500">
                  Longitude
                </label>
                <input
                  id="longitude"
                  type="number"
                  min={-180}
                  max={180}
                  step="any"
                  value={lon}
                  onChange={(e) => setLon(e.target.value)}
                  required
                  placeholder="77.5946"
                  className="mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>
          </CardContent>
        </Card>

        {error && (
          <p className="text-sm text-red-600 bg-red-50 rounded-lg p-3">
            {error}
          </p>
        )}

        <Button
          type="submit"
          loading={loading}
          disabled={locLoading}
          size="lg"
          className="w-full"
        >
          Submit report
        </Button>
      </form>
    </div>
  );
}
