import { lazy, Suspense, useEffect, useRef, useState } from "react";

import { fetchRippleGraphAndDrop, type RippleGraphAndDrop } from "../api";
import HamalTopBar from "../components/HamalTopBar";
import PanelFallback from "../components/PanelFallback";
import { useError } from "../contexts/ErrorContext";
import { useLoad } from "../contexts/LoadContext";
import { mapRegions } from "../data/snapshot";
import {
  captureDeviceLocation,
  regionIdForLocation,
  regionIdFromStoredLocation,
} from "../utils/deviceLocation";

const CausalGraph = lazy(() => import("../components/CausalGraph"));
const FloodMap = lazy(() => import("../components/FloodMap"));

const rippleLoadKey = "ripple";

export default function HamalDashboard() {
  const { startLoading, stopLoading } = useLoad();
  const { setError } = useError();
  const [selectedRegionId, setSelectedRegionId] = useState<string | null>(regionIdFromStoredLocation);
  const [rippleData, setRippleData] = useState<RippleGraphAndDrop | null>(null);
  const userPickedRegion = useRef(false);
  const selectedRegion = mapRegions.find((region) => region.id === selectedRegionId) ?? null;
  const graphOpen = Boolean(selectedRegion);

  function selectRegion(regionId: string) {
    userPickedRegion.current = true;
    setSelectedRegionId((current) => (current === regionId ? null : regionId));
  }

  useEffect(() => {
    let active = true;

    async function selectAreaFromDevice() {
      const location = await captureDeviceLocation();
      if (!active || !location || userPickedRegion.current) {
        return;
      }
      setSelectedRegionId(regionIdForLocation(location.lat, location.lng));
    }

    selectAreaFromDevice();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;

    async function loadRippleGraphAndDrop() {
      startLoading(rippleLoadKey);
      try {
        const data = await fetchRippleGraphAndDrop();
        if (active) {
          setRippleData(data);
        }
      } catch (loadError) {
        if (active) {
          setError((loadError as Error).message || "טעינת הגרף נכשלה.");
        }
      } finally {
        stopLoading(rippleLoadKey);
      }
    }

    void loadRippleGraphAndDrop();
    return () => {
      active = false;
    };
  }, [setError, startLoading, stopLoading]);

  return (
    <div className="flex min-h-screen flex-col bg-hamal-bg font-hebrew text-hamal-text lg:h-screen lg:overflow-hidden">
      <HamalTopBar />

      <main className="flex flex-1 flex-col gap-3 overflow-y-auto p-3 lg:overflow-hidden">
        <div className="flex min-h-0 flex-1 flex-col gap-3 lg:flex-row">
          <div className="min-h-0 lg:h-full lg:w-[42rem]">
            <Suspense fallback={<PanelFallback label="טוען מפה..." />}>
              <FloodMap selectedId={selectedRegionId} onSelect={selectRegion} />
            </Suspense>
          </div>

          <div className="min-h-0 flex-1 lg:h-full">
            <Suspense fallback={<PanelFallback label="טוען גרף..." />}>
              <CausalGraph region={selectedRegion} open={graphOpen} rippleData={rippleData} />
            </Suspense>
          </div>
        </div>
      </main>
    </div>
  );
}
