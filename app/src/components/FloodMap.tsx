import { useEffect } from "react";
import L from "leaflet";
import { MapContainer, Marker, Pane, Polygon, TileLayer, useMap } from "react-leaflet";
import "leaflet/dist/leaflet.css";

import israelGeo from "../data/israel.json";
import westBankGeo from "../data/westbank.json";
import { mapCities, mapRegions, type AlertItem } from "../data/snapshot";
import { riskHex } from "../utils/riskColors";
import AlertList from "./AlertList";
import RiskLegend from "./RiskLegend";

interface FloodMapProps {
  notificationCount: number;
  selectedId: string | null;
  onSelect: (regionId: string) => void;
  alerts: AlertItem[];
  alertsLoading: boolean;
  selectedAlertId: string | null;
  onSelectAlert: (alertId: string) => void;
}

interface IsraelGeoJson {
  features: Array<{
    geometry: {
      coordinates: number[][][];
    };
  }>;
}

const israelBounds: L.LatLngBoundsExpression = [
  [29.45, 34.2],
  [33.35, 35.92],
];

const labelShiftX: Record<string, number> = {
  haifa: -34,
  hefer: 36,
  center: -30,
  jerusalem: 18,
  "beer-sheva": 8,
};

const israelRing = (israelGeo as IsraelGeoJson).features[0].geometry.coordinates[0];
const israelLatLngs: [number, number][] = israelRing.map(([lng, lat]) => [lat, lng]);
const westBankRing = (westBankGeo as IsraelGeoJson).features[0].geometry.coordinates[0];
const westBankLatLngs: [number, number][] = westBankRing.map(([lng, lat]) => [lat, lng]);
const worldRing: [number, number][] = [
  [-90, -180],
  [90, -180],
  [90, 180],
  [-90, 180],
];
const outsideIsraelMask: [number, number][][] = [
  worldRing,
  [...israelLatLngs].reverse(),
  [...westBankLatLngs].reverse(),
];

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
    iconSize: [Math.max(96, name.length * 8 + 20), 42],
    iconAnchor: [Math.max(96, name.length * 8 + 20) / 2, 16],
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

export default function FloodMap({
  notificationCount,
  selectedId,
  onSelect,
  alerts,
  alertsLoading,
  selectedAlertId,
  onSelectAlert,
}: FloodMapProps) {
  const selectedRegion = mapRegions.find((region) => region.id === selectedId) ?? null;

  function selectRegion(regionId: string) {
    onSelect(regionId);
  }

  return (
    <section className="flex h-full min-h-[520px] flex-col rounded-xl border border-hamal-border bg-hamal-panel p-4 lg:min-h-0">
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-sm font-bold text-hamal-text">מפת סיכון שיטפונות</h2>
        <span className="text-xs text-hamal-muted">{notificationCount} התראות</span>
      </div>
      <div className="mt-3">
        <RiskLegend />
      </div>
      <div className="mt-3 flex min-h-[460px] flex-1 gap-3 overflow-hidden lg:min-h-0">
        <AlertList
          alerts={alerts}
          loading={alertsLoading}
          selectedId={selectedAlertId}
          onSelect={onSelectAlert}
        />
        <div className="relative min-h-0 min-w-0 flex-1 overflow-hidden rounded-lg" dir="ltr">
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
          <Pane name="flood-sectors" style={{ zIndex: 420 }}>
            {mapRegions.map((region) => {
              const selected = region.id === selectedId;
              const clear = region.score === 0;
              return (
                <Polygon
                  key={region.id}
                  positions={region.boundary}
                  pathOptions={{
                    color: selected ? "#e6edf7" : "#d7e3f4",
                    weight: selected ? 2.6 : 1.6,
                    fillColor: clear ? "#000000" : riskHex[region.level],
                    fillOpacity: clear ? 0 : selected ? 0.9 : 0.82,
                  }}
                  eventHandlers={{
                    click: () => selectRegion(region.id),
                  }}
                />
              );
            })}
          </Pane>
          <Pane name="israel-mask" style={{ zIndex: 460 }}>
            <Polygon
              positions={outsideIsraelMask}
              interactive={false}
              pathOptions={{
                fillColor: "#1c2433",
                fillOpacity: 1,
                stroke: false,
              }}
            />
            <Polygon
              positions={israelLatLngs}
              interactive={false}
              pathOptions={{
                color: "#e6edf7",
                weight: 2,
                fill: false,
              }}
            />
            <Polygon
              positions={westBankLatLngs}
              interactive={false}
              pathOptions={{
                color: "#e6edf7",
                weight: 2,
                fill: false,
              }}
            />
          </Pane>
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
            const score = region.score;
            const fill = score === 0 ? "rgba(10,16,29,0.82)" : riskHex[region.level];
            const textColor = score === 0 || region.level === "danger" ? "#ffffff" : "#0a101d";
            return (
              <Marker
                key={region.id}
                position={[region.lat, region.lng]}
                icon={regionIcon(
                  region.name,
                  score,
                  fill,
                  textColor,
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
      </div>
      <p className="mt-2 text-xs text-hamal-muted">
        {selectedRegion
          ? `${selectedRegion.name}: ${selectedRegion.score.toFixed(1)}`
          : "לחץ על אזור במפה כדי לבחור אותו"}
      </p>
    </section>
  );
}
