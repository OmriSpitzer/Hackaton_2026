import type { ReactNode } from "react";

import { ErrorProvider } from "./ErrorContext";
import { LoadProvider } from "./LoadContext";
import { UserProvider } from "./UserContext";

export default function AppProviders({ children }: { children: ReactNode }) {
  return (
    <ErrorProvider>
      <LoadProvider>
        <UserProvider>{children}</UserProvider>
      </LoadProvider>
    </ErrorProvider>
  );
}
