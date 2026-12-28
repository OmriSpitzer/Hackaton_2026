import { lazy, Suspense } from "react";

import PanelFallback from "./components/PanelFallback";
import { useError } from "./contexts/ErrorContext";
import { useUser } from "./contexts/UserContext";

const HamalDashboard = lazy(() => import("./pages/HamalDashboard"));

export default function App() {
  const { isSignedIn } = useUser();
  const { error } = useError();

  if (!isSignedIn) {
    return (
      <PanelFallback
        label={error || 'מתחבר לחמ"ל...'}
        full
      />
    );
  }

  return (
    <Suspense fallback={<PanelFallback label="טוען..." full />}>
      <HamalDashboard />
    </Suspense>
  );
}
