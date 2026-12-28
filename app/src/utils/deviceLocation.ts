import { mapRegions } from "../data/snapshot";

export interface DeviceLocation {
  lat: number;
  lng: number;
}

const locationStorageKey = "adva-device-location";
const geolocationTimeoutMs = 10000;
const geolocationMaxAgeMs = 5 * 60 * 1000;

let inFlightCapture: Promise<DeviceLocation | null> | null = null;

function isFiniteCoordinate(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function isDeviceLocation(value: unknown): value is DeviceLocation {
  if (!value || typeof value !== "object") {
    return false;
  }
  const location = value as DeviceLocation;
  return isFiniteCoordinate(location.lat) && isFiniteCoordinate(location.lng);
}

export function readStoredDeviceLocation(): DeviceLocation | null {
  const stored = localStorage.getItem(locationStorageKey);
  if (!stored) {
    return null;
  }
  try {
    const location = JSON.parse(stored) as unknown;
    return isDeviceLocation(location) ? location : null;
  } catch {
    return null;
  }
}

export function storeDeviceLocation(location: DeviceLocation) {
  localStorage.setItem(locationStorageKey, JSON.stringify(location));
}

function pointInBoundary(lat: number, lng: number, boundary: [number, number][]): boolean {
  let inside = false;
  for (let i = 0, j = boundary.length - 1; i < boundary.length; j = i++) {
    const [latI, lngI] = boundary[i];
    const [latJ, lngJ] = boundary[j];
    const crosses =
      lngI > lng !== lngJ > lng && lat < ((latJ - latI) * (lng - lngI)) / (lngJ - lngI) + latI;
    if (crosses) {
      inside = !inside;
    }
  }
  return inside;
}

function distanceSquared(lat: number, lng: number, regionLat: number, regionLng: number): number {
  const dLat = lat - regionLat;
  const dLng = lng - regionLng;
  return dLat * dLat + dLng * dLng;
}

export function regionIdForLocation(lat: number, lng: number): string | null {
  if (!isFiniteCoordinate(lat) || !isFiniteCoordinate(lng) || mapRegions.length === 0) {
    return null;
  }

  const containing = mapRegions.filter((region) => pointInBoundary(lat, lng, region.boundary));
  const candidates = containing.length > 0 ? containing : mapRegions;
  let nearest = candidates[0];
  let nearestDistance = distanceSquared(lat, lng, nearest.lat, nearest.lng);

  for (let i = 1; i < candidates.length; i += 1) {
    const region = candidates[i];
    const distance = distanceSquared(lat, lng, region.lat, region.lng);
    if (distance < nearestDistance) {
      nearest = region;
      nearestDistance = distance;
    }
  }

  return nearest.id;
}

export function regionIdFromStoredLocation(): string | null {
  const location = readStoredDeviceLocation();
  if (!location) {
    return null;
  }
  return regionIdForLocation(location.lat, location.lng);
}

function readBrowserLocation(): Promise<DeviceLocation | null> {
  if (!navigator.geolocation) {
    return Promise.resolve(null);
  }

  return new Promise((resolve) => {
    navigator.geolocation.getCurrentPosition(
      (position) => {
        const location = {
          lat: position.coords.latitude,
          lng: position.coords.longitude,
        };
        if (!isDeviceLocation(location)) {
          resolve(null);
          return;
        }
        storeDeviceLocation(location);
        resolve(location);
      },
      () => {
        resolve(null);
      },
      {
        enableHighAccuracy: false,
        timeout: geolocationTimeoutMs,
        maximumAge: geolocationMaxAgeMs,
      },
    );
  });
}

export function captureDeviceLocation(): Promise<DeviceLocation | null> {
  if (inFlightCapture) {
    return inFlightCapture;
  }

  inFlightCapture = readBrowserLocation().finally(() => {
    inFlightCapture = null;
  });
  return inFlightCapture;
}
