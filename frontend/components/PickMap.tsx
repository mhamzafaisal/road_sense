"use client";
import { useEffect } from "react";
import { CircleMarker, MapContainer, TileLayer, useMap, useMapEvents } from "react-leaflet";
import type { Spot } from "@/lib/api";

function Pin({ spot, onPick }: { spot: Spot | null; onPick: (s: Spot) => void }) {
  const map = useMap();
  useMapEvents({ click: (e) => onPick({ lat: e.latlng.lat, lng: e.latlng.lng }) });
  useEffect(() => {
    if (spot) map.setView([spot.lat, spot.lng], Math.max(map.getZoom(), 17));
  }, [map, spot]);
  return spot ? (
    <CircleMarker center={[spot.lat, spot.lng]} radius={11}
      pathOptions={{ color: "#111", fillColor: "#ffc928", fillOpacity: 1 }} />
  ) : null;
}

export default function PickMap(props: { spot: Spot | null; onPick: (s: Spot) => void }) {
  return (
    <MapContainer center={[30.4, 69.3]} zoom={5} className="z-0 h-60 rounded-xl">
      <TileLayer url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" attribution="© OpenStreetMap contributors" />
      <Pin {...props} />
    </MapContainer>
  );
}
