"use client";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";

export type Status = "New" | "In progress" | "Fixed";

export type Report = {
  id: number;
  image_path: string;
  latitude: number;
  longitude: number;
  severity: string;
  status: Status;
  confirmations: number;
  complaint_text: string;
  created_at: string;
};

export const colors: Record<string, string> = { High: "#f87171", Medium: "#fbbf24", Low: "#4ade80" };

export function useReports() {
  const [reports, setReports] = useState<Report[] | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    setError("");
    api<Report[]>("/api/reports").then(setReports).catch((e: Error) => setError(e.message));
  }, []);

  useEffect(load, [load]);
  return { reports, setReports, error, setError, load };
}
