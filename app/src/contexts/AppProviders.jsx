import { ErrorProvider } from "./ErrorContext.jsx";
import { LoadProvider } from "./LoadContext.jsx";
import { UiProvider } from "./UiContext.jsx";
import { UserProvider } from "./UserContext.jsx";

export default function AppProviders({ children }) {
  return (
    <ErrorProvider>
      <LoadProvider>
        <UserProvider>
          <UiProvider>{children}</UiProvider>
        </UserProvider>
      </LoadProvider>
    </ErrorProvider>
  );
}
