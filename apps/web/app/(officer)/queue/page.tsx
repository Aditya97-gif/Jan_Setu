"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, Ticket } from "@/lib/api";
import { severityColor } from "@/lib/utils";

export default function OfficerQueuePage() {
  const [tickets, setTickets] = useState<Ticket[]>();
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("");
  useEffect(() => {
    api.fixmycity
      .queue()
      .then((d) => setTickets(d.tickets))
      .catch((e) => setError(e.message));
  }, []);
  const list = tickets?.filter((t) => !filter || t.severity_label === filter);
  return (
    <div className="wrap py-10">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold">Officer queue</h1>
          <p className="mt-1 text-sm text-slate-600">
            Up to 100 active reports, highest severity first
          </p>
        </div>
        <select
          className="rounded-lg border bg-white p-3 text-sm"
          aria-label="Filter by severity"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        >
          <option value="">All severities</option>
          {["critical", "high", "medium", "low"].map((f) => (
            <option key={f}>{f}</option>
          ))}
        </select>
      </div>
      {error ? (
        <p role="alert">{error}</p>
      ) : (
        !list?.length && <p>{list ? "No reports found." : "Loading…"}</p>
      )}
      {list?.map((t) => (
        <Link
          key={t.id}
          href={`/ticket/${t.id}`}
          className="mb-3 flex flex-wrap items-center gap-5 rounded-xl border bg-white p-5 text-sm capitalize hover:border-teal-600"
        >
          <span className="font-mono uppercase">{t.id.slice(0, 8)}</span>
          <strong className={severityColor(t.severity)}>
            {t.severity_label} ({t.severity})
          </strong>
          <strong>{t.category?.replaceAll("_", " ")}</strong>
          <span>{t.ward_id}</span>
          <span>{t.status.replaceAll("_", " ")}</span>
          <span className="ml-auto text-teal-700">View →</span>
        </Link>
      ))}
    </div>
  );
}
