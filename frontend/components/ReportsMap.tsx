"use client";
import { useEffect } from "react";
import { CircleMarker, MapContainer, Popup, TileLayer, useMap } from "react-leaflet";
import { colors, type Report } from "@/lib/useReports";

function Fit({ reports }: { reports: Report[] }) {
  const map = useMap();
  useEffect(() => {
    if (reports.length)
      map.fitBounds(reports.map((r) => [r.latitude, r.longitude] as [number, number]), { maxZoom: 16, padding: [30, 30] });
  }, [map, reports]);
  return null;
}

export default function ReportsMap({ reports }: { reports: Report[] }) {
  return (
    <MapContainer center={[30.4, 69.3]} zoom={5} className="z-0 h-[65vh] rounded-xl">
      <TileLayer url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" attribution="© OpenStreetMap contributors" />
      {reports.map((r) => (
        <CircleMarker key={r.id} center={[r.latitude, r.longitude]} radius={11}
          pathOptions={{ color: "#111", fillColor: colors[r.severity] ?? "#d1d5db", fillOpacity: 1 }}>
          <Popup>
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={r.image_path} alt={`Report ${r.id}`} width={180} />
            <b>#{r.id}: {r.severity}</b><br />{r.status}, seen {r.confirmations}×<br />{r.complaint_text}
          </Popup>
        </CircleMarker>
      ))}
      <Fit reports={reports} />
    </MapContainer>
  );
}
