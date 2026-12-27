"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, Ticket } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function TicketDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [ticket, setTicket] = useState<Ticket>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let active = true;
    api.fixmycity
      .getTicket(id)
      .then((t) => {
        if (active) setTicket(t);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [id]);

  async function update(status: string) {
    if (!ticket) return;
    setBusy(true);
    setError("");
    try {
      await api.fixmycity.updateStatus(id, status);
      setTicket({ ...ticket, status });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not update report");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-5 px-5 py-10">
      <div className="flex gap-6 text-sm text-teal-700">
        <Link href="/dashboard">← Public dashboard</Link>
        <Link href="/queue">Officer queue</Link>
      </div>
      <h1 className="text-3xl font-bold">
        Ticket {id.slice(0, 8).toUpperCase()}
      </h1>
      {error && (
        <p role="alert" className="text-red-700">
          {error}
        </p>
      )}
      {ticket ? (
        <Card>
          <CardHeader>
            <CardTitle className="capitalize">
              {ticket.category?.replaceAll("_", " ")}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <p className="mb-5 break-words">{ticket.description}</p>
            <dl className="grid grid-cols-2 gap-4 text-sm">
              {[
                ["Status", ticket.status.replaceAll("_", " ")],
                ["Severity", ticket.severity],
                ["Ward", ticket.ward_id],
                ["Authority", ticket.authority],
              ].map(([k, v]) => (
                <div key={k}>
                  <dt className="text-slate-500">{k}</dt>
                  <dd className="font-semibold capitalize">{v ?? "—"}</dd>
                </div>
              ))}
            </dl>
            <details className="mt-6 border-t pt-4">
              <summary className="cursor-pointer font-semibold">
                Officer actions
              </summary>
              <p className="my-3 text-sm">
                Sign in with an officer or admin account to change the status.
              </p>
              <div className="flex flex-wrap gap-3">
                {["in_progress", "resolved", "escalated"].map((status) => (
                  <Button
                    key={status}
                    disabled={busy || ticket.status === status}
                    onClick={() => update(status)}
                    className="capitalize"
                  >
                    {status.replace("_", " ")}
                  </Button>
                ))}
              </div>
            </details>
          </CardContent>
        </Card>
      ) : (
        !error && <p>Loading…</p>
      )}
    </div>
  );
}
