export type Severity = "High" | "Medium" | "Low" | null;

export type Analysis = {
  analysis_id: string;
  status: "ok" | "no_damage" | "unclear";
  severity: Severity;
  explanation: string;
  detections: { class: string; confidence: number; box: [number, number, number, number] }[];
  image_path: string;
  complaint_draft: string | null;
  duplicates: { report_id: number; distance_m: number }[];
  agent_steps: { tool: string; summary: string }[];
};

export type Spot = { lat: number; lng: number };

export async function api<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, options);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(typeof body.detail === "string" ? body.detail : "Server error. Is the backend running?");
  }
  return res.json();
}
