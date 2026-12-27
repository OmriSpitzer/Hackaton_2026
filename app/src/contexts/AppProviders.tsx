import type { ReactNode } from "react";

import { ErrorProvider } from "./ErrorContext";
import { LoadProvider } from "./LoadContext";
import { UiProvider } from "./UiContext";
import { UserProvider } from "./UserContext";

export default function AppProviders({ children }: { children: ReactNode }) {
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
