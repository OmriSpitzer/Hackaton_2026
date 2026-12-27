import { useUser } from "./contexts/UserContext.jsx";
import SignIn from "./pages/SignIn.jsx";
import Workspace from "./pages/Workspace.jsx";

export default function App() {
  const { isSignedIn } = useUser();

  if (!isSignedIn) {
    return <SignIn />;
  }

  return <Workspace />;
}
