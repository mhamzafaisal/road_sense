"use client";
import dynamic from "next/dynamic";
import States from "@/components/States";
import { colors, useReports } from "@/lib/useReports";

const ReportsMap = dynamic(() => import("@/components/ReportsMap"), { ssr: false });

export default function MapPage() {
  const { reports, error, load } = useReports();
  return (
    <>
      <h1 className="mb-3 text-3xl font-black">Damage map</h1>
      <ul className="mb-3 flex gap-4">
        {Object.entries(colors).map(([name, color]) => (
          <li key={name} className="flex items-center gap-2">
            <span className="h-4 w-4 rounded-full" style={{ background: color }} />{name}
          </li>
        ))}
      </ul>
      <States loading={!reports} error={error} empty={reports?.length === 0} retry={load} />
      <ReportsMap reports={reports ?? []} />
    </>
  );
}
