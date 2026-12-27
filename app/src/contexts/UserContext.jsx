import { createContext, useCallback, useContext, useMemo, useState } from "react";

import { loginUser } from "../api.js";
import { useError } from "./ErrorContext.jsx";
import { useLoad } from "./LoadContext.jsx";

const UserContext = createContext(null);
const userStorageKey = "adva-user";
const signInLoadKey = "signIn";

export function readStoredUser() {
  const stored = localStorage.getItem(userStorageKey);
  if (!stored) {
    return null;
  }
  try {
    const user = JSON.parse(stored);
    if (!user?.id || !user?.username) {
      return null;
    }
    return user;
  } catch {
    return null;
  }
}

function storeUser(user) {
  localStorage.setItem(userStorageKey, JSON.stringify(user));
}

function clearStoredUser() {
  localStorage.removeItem(userStorageKey);
}

export function UserProvider({ children }) {
  const { setError, clearError } = useError();
  const { startLoading, stopLoading } = useLoad();
  const [user, setUser] = useState(readStoredUser);

  const signIn = useCallback(
    async (username, password) => {
      clearError();
      startLoading(signInLoadKey);
      try {
        const nextUser = await loginUser({ username, password });
        storeUser(nextUser);
        setUser(nextUser);
        return true;
      } catch (loginError) {
        setError(loginError.message || "Sign in failed.");
        return false;
      } finally {
        stopLoading(signInLoadKey);
      }
    },
    [clearError, setError, startLoading, stopLoading],
  );

  const signOut = useCallback(() => {
    clearStoredUser();
    setUser(null);
    clearError();
  }, [clearError]);

  const value = useMemo(
    () => ({
      user,
      isSignedIn: Boolean(user),
      signIn,
      signOut,
    }),
    [user, signIn, signOut],
  );

  return <UserContext.Provider value={value}>{children}</UserContext.Provider>;
}

export function useUser() {
  const context = useContext(UserContext);
  if (!context) {
    throw new Error("useUser must be used within UserProvider");
  }
  return context;
}
