"use client";
import dynamic from "next/dynamic";
import { useState } from "react";
import { api, type Analysis, type Spot } from "@/lib/api";

const PickMap = dynamic(() => import("@/components/PickMap"), { ssr: false });

const badge = { High: "bg-red-400", Medium: "bg-amber-400", Low: "bg-green-400" };
const button = "w-full rounded-xl px-5 py-4 text-lg font-bold disabled:opacity-50";

const locate = () =>
  new Promise<Spot | null>((done) => {
    if (!navigator.geolocation) return done(null);
    navigator.geolocation.getCurrentPosition(
      (p) => done({ lat: p.coords.latitude, lng: p.coords.longitude }),
      () => done(null),
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 },
    );
  });

export default function CapturePage() {
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [data, setData] = useState<Analysis | null>(null);
  const [spot, setSpot] = useState<Spot | null>(null);
  const [note, setNote] = useState("");
  const [size, setSize] = useState({ w: 0, h: 0 });

  async function capture(input: HTMLInputElement) {
    const photo = input.files?.[0];
    input.value = "";
    if (!photo) return;
    setData(null); setSpot(null); setError(""); setNotice(""); setSize({ w: 0, h: 0 });
    setBusy("Getting your location…");
    const here = await locate();
    setSpot(here);
    setBusy("Checking the road…");
    const form = new FormData();
    form.append("image", photo);
    if (here) {
      form.append("lat", String(here.lat));
      form.append("lng", String(here.lng));
    }
    try {
      const result = await api<Analysis>("/api/analyze", { method: "POST", body: form });
      setData(result);
      setNote(result.complaint_draft ?? "Road photo saved for manual review.");
    } catch (e) {
      setError((e as Error).message);
    }
    setBusy("");
  }

  async function save(duplicate: number | null) {
    if (!data) return;
    if (!spot && duplicate === null) return setError("Tap the map to set the location, then save.");
    setBusy("Saving…"); setError("");
    try {
      await api("/api/reports", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          analysis_id: data.analysis_id, complaint_text: note,
          latitude: spot?.lat ?? null, longitude: spot?.lng ?? null, duplicate_of: duplicate,
        }),
      });
      setData(null);
      setNotice(duplicate === null ? "Report saved." : `Report #${duplicate} confirmed.`);
    } catch (e) {
      setError((e as Error).message);
    }
    setBusy("");
  }

  return (
    <div className="space-y-6">
      <div className={data ? "" : "grid items-center gap-10 py-4 lg:grid-cols-2"}>
        <div className="space-y-5">
          {!data && (
            <>
              <h1 className="text-4xl font-black leading-tight sm:text-6xl">Photograph the damage. Get it reported.</h1>
              <p className="max-w-md text-lg text-gray-300">RoadSense finds potholes and cracks, rates how serious they are and drafts the complaint for you.</p>
            </>
          )}
          <label className={`${button} block max-w-md cursor-pointer bg-lane text-center text-black hover:brightness-110 focus-within:outline-4 ${busy ? "pointer-events-none opacity-50" : ""}`}>
            {data ? "Take another photo" : "Take a road photo"}
            <input type="file" accept="image/*" capture="environment" className="sr-only"
              disabled={!!busy} onChange={(e) => capture(e.target)} />
          </label>
          <div role="status" className="max-w-md">
            {busy && <p className="card animate-pulse text-lg">{busy}</p>}
            {error && <p className="rounded-xl border-2 border-red-400 p-3">{error}</p>}
            {notice && <p className="rounded-xl border-2 border-green-400 p-3">{notice}</p>}
          </div>
        </div>
        {!data && (
          <ol className="relative space-y-4 pl-8 before:absolute before:inset-y-0 before:left-2 before:w-1.5 before:bg-[repeating-linear-gradient(var(--color-lane)_0_24px,transparent_24px_40px)]">
            {[["Take a photo", "Allow location so the spot is saved with it."],
              ["Check the result", "See the damage boxed, with its priority."],
              ["Save the report", "Edit the complaint, then find it on the map."]].map(([t, d]) => (
              <li key={t} className="card"><h2 className="text-xl font-extrabold">{t}</h2><p className="text-gray-300">{d}</p></li>
            ))}
          </ol>
        )}
      </div>

      {data && (
        <section className="grid items-start gap-6 lg:grid-cols-[1.2fr_1fr]">
          <div className="space-y-4">
          <div className="relative">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={data.image_path} alt="Your road photo" className="w-full rounded-xl"
              onLoad={(e) => setSize({ w: e.currentTarget.naturalWidth, h: e.currentTarget.naturalHeight })} />
            {size.w > 0 && (
              <svg viewBox={`0 0 ${size.w} ${size.h}`} className="absolute inset-0 h-full w-full">
                {data.detections.map((d, i) => {
                  const [x1, y1, x2, y2] = d.box;
                  return (
                    <g key={i}>
                      <rect x={x1} y={y1} width={x2 - x1} height={y2 - y1} fill="none" stroke="#ffc928" strokeWidth={size.w / 150} />
                      <text x={x1} y={Math.max(y1 - size.w / 100, size.w / 25)} fontSize={size.w / 28} fontWeight="bold"
                        fill="#ffc928" stroke="#000" strokeWidth={size.w / 200} paintOrder="stroke">
                        {d.class.replaceAll("_", " ")} {Math.round(d.confidence * 100)}%
                      </text>
                    </g>
                  );
                })}
              </svg>
            )}
          </div>

          <p className="card">
            <span className={`mr-2 rounded px-2 py-1 font-bold text-black ${data.severity ? badge[data.severity] : "bg-gray-300"}`}>
              {data.status === "no_damage" ? "No supported damage detected"
                : data.severity ? `${data.severity} priority` : "Needs review"}
            </span>
            {data.explanation}
          </p>
          {data.status === "unclear" && <p className="text-lane">Photo is unclear. Move closer and take it again in good light.</p>}

          <details className="card">
            <summary className="cursor-pointer font-bold">Agent steps</summary>
            <ol className="mt-2 list-decimal pl-5 text-gray-300">
              {data.agent_steps.map((s, i) => <li key={i}><b>{s.tool}</b>: {s.summary}</li>)}
            </ol>
          </details>

          </div>
          {data.status !== "no_damage" && (
            <div className="card space-y-4">
              <div>
                <p className="mb-2">{spot ? `Location: ${spot.lat.toFixed(5)}, ${spot.lng.toFixed(5)}. Tap the map to move the pin.` : "No GPS. Tap the map where the photo was taken."}</p>
                <PickMap spot={spot} onPick={(s) => { setSpot(s); setError(""); }} />
              </div>
              <label className="block">
                Complaint (you can edit it)
                <textarea rows={4} value={note} onChange={(e) => setNote(e.target.value)}
                  className="mt-1 w-full rounded-xl border border-gray-600 bg-road p-3" />
              </label>
              {data.duplicates[0] && (
                <button className={`${button} border-2 border-lane`} disabled={!!busy} onClick={() => save(data.duplicates[0].report_id)}>
                  Confirm report #{data.duplicates[0].report_id} ({Math.round(data.duplicates[0].distance_m)} m away)
                </button>
              )}
              <button className={`${button} bg-lane text-black`} disabled={!!busy} onClick={() => save(null)}>
                {data.duplicates[0] ? "Save as a new report" : "Save report"}
              </button>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
