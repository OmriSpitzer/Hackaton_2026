import { lazy, Suspense } from "react";

import PanelFallback from "./components/PanelFallback";
import { useUser } from "./contexts/UserContext";

const SignIn = lazy(() => import("./pages/SignIn"));
const HamalDashboard = lazy(() => import("./pages/HamalDashboard"));

export default function App() {
  const { isSignedIn } = useUser();

  return (
    <Suspense fallback={<PanelFallback label="טוען..." full />}>
      {isSignedIn ? <HamalDashboard /> : <SignIn />}
    </Suspense>
  );
}
