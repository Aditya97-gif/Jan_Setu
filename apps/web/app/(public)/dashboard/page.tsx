"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { ChartColumn, Download } from "lucide-react";
import { api, Ticket } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { severityColor } from "@/lib/utils";

const filters = ["all", "open", "in_progress", "resolved"];
const pageSize = 20;

export default function DashboardPage() {
  const [filter, setFilter] = useState("all");
  const [page, setPage] = useState(0);
  const [attempt, setAttempt] = useState(0);
  const [stats, setStats] = useState<Record<string, unknown>>();
  const [data, setData] = useState<{ tickets: Ticket[]; total: number }>();
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    api.fixmycity
      .getStats()
      .then((s) => {
        if (active) setStats(s);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [attempt]);

  useEffect(() => {
    let active = true;
    const params = new URLSearchParams({
      skip: String(page * pageSize),
      limit: String(pageSize),
    });
    if (filter !== "all") params.set("status", filter);
    api.fixmycity
      .getTickets(params.toString())
      .then((result) => {
        if (active) setData(result);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [page, filter, attempt]);

  return (
    <div className="wrap py-10">
      <div className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <h1 className="flex items-center gap-3 text-3xl font-bold tracking-tight">
          <ChartColumn className="text-teal-700" />
          Public dashboard
        </h1>
        <a
          className="action secondary"
          href={api.fixmycity.exportUrl}
          download="reports.csv"
        >
          <Download size={16} />
          Export CSV
        </a>
      </div>
      {error && (
        <div className="mb-5 flex items-center gap-4 text-red-700" role="alert">
          {error}
          <Button
            onClick={() => {
              setError("");
              setAttempt((n) => n + 1);
            }}
          >
            Retry
          </Button>
        </div>
      )}
      <div className="mb-8 grid grid-cols-2 gap-4 md:grid-cols-4">
        {[
          ["Total reports", stats?.total_reports, "text-blue-700"],
          ["Open", stats?.open, "text-orange-700"],
          ["In progress", stats?.in_progress, "text-violet-700"],
          ["Resolved", stats?.resolved, "text-teal-700"],
        ].map(([label, value, color]) => (
          <Card key={String(label)}>
            <CardContent>
              <p className="text-sm text-slate-600">{String(label)}</p>
              <p className={`mt-1 text-3xl font-bold ${color}`}>
                {String(value ?? "—")}
              </p>
            </CardContent>
          </Card>
        ))}
      </div>
      <Card>
        <CardHeader className="flex flex-wrap items-center justify-between gap-3">
          <CardTitle>Recent reports</CardTitle>
          <div className="flex flex-wrap gap-2">
            {filters.map((f) => (
              <button
                key={f}
                aria-pressed={f === filter}
                onClick={() => {
                  if (f !== filter) {
                    setData(undefined);
                    setFilter(f);
                    setPage(0);
                  }
                }}
                className="rounded-full border px-3 py-1.5 text-sm capitalize aria-pressed:bg-teal-700 aria-pressed:text-white"
              >
                {f.replace("_", " ")}
              </button>
            ))}
          </div>
        </CardHeader>
        <CardContent className="overflow-auto">
          {data?.tickets.length ? (
            <table className="w-full min-w-[650px] text-left text-sm">
              <thead>
                <tr>
                  {[
                    "Ticket",
                    "Category",
                    "Status",
                    "Severity",
                    "Coordinates",
                  ].map((h) => (
                    <th key={h} className="pb-3 font-medium text-slate-500">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.tickets.map((t) => (
                  <tr key={t.id} className="border-t capitalize">
                    <td className="py-4 font-mono uppercase text-teal-700 underline">
                      <Link href={`/ticket/${t.id}`}>{t.id.slice(0, 8)}</Link>
                    </td>
                    <td>{t.category?.replaceAll("_", " ")}</td>
                    <td>{t.status.replaceAll("_", " ")}</td>
                    <td className={severityColor(t.severity)}>{t.severity}</td>
                    <td>
                      {t.lat?.toFixed(4) ?? "—"}, {t.lon?.toFixed(4) ?? "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <p role="status" className="py-6 text-center text-slate-500">
              {data
                ? "No reports match this filter."
                : error
                  ? "Reports unavailable"
                  : "Loading reports…"}
            </p>
          )}
          {data && data.total > pageSize && (
            <div className="mt-4 flex justify-between">
              <Button disabled={!page} onClick={() => setPage(page - 1)}>
                Previous
              </Button>
              <Button
                disabled={(page + 1) * pageSize >= data.total}
                onClick={() => setPage(page + 1)}
              >
                Next
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
      {stats?.avg_resolution_hours != null && (
        <p className="mt-5 text-sm text-slate-600">
          Average resolution time of{" "}
          {Number(stats.avg_resolution_hours).toFixed(1)} hours
        </p>
      )}
    </div>
  );
}
