import { useEffect, useState } from "react";
import L from "leaflet";
import { MapContainer, Marker, TileLayer, useMap } from "react-leaflet";
import "leaflet/dist/leaflet.css";

import { mapCities, mapRegions } from "../data/snapshot";
import { riskHex } from "../utils/riskColors";
import RiskLegend from "./RiskLegend";

interface FloodMapProps {
  notificationCount: number;
}

const israelBounds: L.LatLngBoundsExpression = [
  [29.45, 34.2],
  [33.35, 35.92],
];

const labelShiftX: Record<string, number> = {
  haifa: -34,
  hefer: 36,
  center: -30,
  jerusalem: 34,
  "beer-sheva": 8,
};

function MapReady() {
  const map = useMap();

  useEffect(() => {
    function refreshMap() {
      map.invalidateSize();
      map.fitBounds(israelBounds, { padding: [16, 16] });
    }

    refreshMap();
    window.addEventListener("resize", refreshMap);
    return () => {
      window.removeEventListener("resize", refreshMap);
    };
  }, [map]);

  return null;
}

function regionIcon(
  name: string,
  score: number,
  color: string,
  textColor: string,
  selected: boolean,
  shiftX: number,
) {
  return L.divIcon({
    className: "border-0 bg-transparent",
    html: `<div style="display:flex;flex-direction:column;align-items:center;transform:translateX(${shiftX}px)${
      selected ? " scale(1.08)" : ""
    }">
      <span style="background:${color};color:${textColor};font-weight:800;border-radius:6px;padding:2px 8px;font-size:13px;line-height:1.2;border:${
        selected ? "2px solid #e6edf7" : "0"
      };box-shadow:0 1px 4px rgba(0,0,0,.45)">${score.toFixed(1)}</span>
      <span style="margin-top:2px;background:rgba(17,28,48,.88);color:#e6edf7;font-size:11px;font-weight:600;white-space:nowrap;border-radius:4px;padding:1px 5px">${name}</span>
    </div>`,
    iconSize: [96, 42],
    iconAnchor: [48, 16],
  });
}

function cityIcon() {
  return L.divIcon({
    className: "border-0 bg-transparent",
    html: `<span style="display:block;width:6px;height:6px;border-radius:999px;background:#8ea1c0"></span>`,
    iconSize: [6, 6],
    iconAnchor: [3, 3],
  });
}

export default function FloodMap({ notificationCount }: FloodMapProps) {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const hasNotifications = notificationCount > 0;
  const selectedRegion = mapRegions.find((region) => region.id === selectedId) ?? null;

  function selectRegion(regionId: string) {
    setSelectedId((current) => (current === regionId ? null : regionId));
  }

  return (
    <section className="flex h-full min-h-[520px] flex-col rounded-xl border border-hamal-border bg-hamal-panel p-4">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-sm font-bold text-hamal-text">מפת סיכון שיטפונות</h2>
        <span className="text-xs text-hamal-muted">{notificationCount} התראות</span>
      </div>
      <div className="mt-3">
        <RiskLegend />
      </div>
      <div className="relative mt-3 min-h-[460px] flex-1 overflow-hidden rounded-lg" dir="ltr">
        <MapContainer
          bounds={israelBounds}
          minZoom={6}
          maxZoom={12}
          scrollWheelZoom
          className="absolute inset-0 h-full w-full"
        >
          <MapReady />
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          {mapCities.map((city) => (
            <Marker
              key={city.name}
              position={[city.lat, city.lng]}
              icon={cityIcon()}
              interactive={false}
            />
          ))}
          {mapRegions.map((region) => {
            const selected = region.id === selectedId;
            const score = hasNotifications ? region.score : 0;
            const fill = hasNotifications ? riskHex[region.level] : "#1b2c48";
            const textColor = hasNotifications && region.level === "danger" ? "#ffffff" : "#0a101d";
            return (
              <Marker
                key={region.id}
                position={[region.lat, region.lng]}
                icon={regionIcon(
                  region.name,
                  score,
                  fill,
                  hasNotifications ? textColor : "#e6edf7",
                  selected,
                  labelShiftX[region.id] ?? 0,
                )}
                eventHandlers={{
                  click: () => selectRegion(region.id),
                }}
              />
            );
          })}
        </MapContainer>
      </div>
      <p className="mt-2 text-xs text-hamal-muted">
        {selectedRegion
          ? `${selectedRegion.name}: ${(hasNotifications ? selectedRegion.score : 0).toFixed(1)}`
          : "לחץ על אזור במפה כדי לבחור אותו"}
      </p>
    </section>
  );
}
