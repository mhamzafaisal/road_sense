"use client";
import { useState } from "react";
import States from "@/components/States";
import { api } from "@/lib/api";
import { colors, useReports, type Status } from "@/lib/useReports";

const statuses: Status[] = ["New", "In progress", "Fixed"];

export default function ReportsPage() {
  const { reports, setReports, error, setError, load } = useReports();

  const [filter, setFilter] = useState("All");
  const all = reports ?? [];
  const shown = all.filter((r) => filter === "All" || r.status === filter);
  const stats = [["Total", all.length], ["High priority", all.filter((r) => r.severity === "High").length],
    ["Open", all.filter((r) => r.status !== "Fixed").length], ["Fixed", all.filter((r) => r.status === "Fixed").length]];

  async function change(id: number, status: Status) {
    setError("");
    try {
      await api(`/api/reports/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status }),
      });
      setReports((list) => list && list.map((r) => (r.id === id ? { ...r, status } : r)));
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <>
      <h1 className="text-3xl font-black">Reports</h1>
      <dl className="my-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {stats.map(([label, value]) => (
          <div key={label} className="card"><dt className="text-gray-300">{label}</dt><dd className="text-3xl font-black">{value}</dd></div>
        ))}
      </dl>
      <div className="mb-4 flex flex-wrap gap-2">
        {["All", ...statuses].map((s) => (
          <button key={s} onClick={() => setFilter(s)} aria-pressed={filter === s}
            className={`rounded-full border px-4 py-2 font-semibold ${filter === s ? "border-lane bg-lane text-black" : "border-kerb"}`}>{s}</button>
        ))}
      </div>
      {all.length > 0 && shown.length === 0 && <p className="text-gray-300">No reports with this status.</p>}
      <States loading={!reports} error={error} empty={reports?.length === 0} retry={load} />
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {shown.map((r) => (
          <li key={r.id} className="card">
            <div className="flex gap-3">
              <a href={r.image_path} target="_blank">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={r.image_path} alt={`Report ${r.id}`} className="h-24 w-24 rounded-lg object-cover" />
              </a>
              <div className="min-w-0 flex-1">
                <p>
                  <b className="mr-2">#{r.id}</b>
                  <span className="rounded px-2 py-0.5 font-bold text-black" style={{ background: colors[r.severity] ?? "#d1d5db" }}>
                    {r.severity}
                  </span>
                </p>
                <p className="text-gray-300">Seen {r.confirmations}×</p>
                <p className="line-clamp-2">{r.complaint_text}</p>
              </div>
            </div>
            <label className="mt-3 block">
              Status
              <select value={r.status} onChange={(e) => change(r.id, e.target.value as Status)}
                className="mt-1 w-full rounded-lg border border-gray-600 bg-road p-3">
                {statuses.map((s) => <option key={s}>{s}</option>)}
              </select>
            </label>
          </li>
        ))}
      </ul>
    </>
  );
}
