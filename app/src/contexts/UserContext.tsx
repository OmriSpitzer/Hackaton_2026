import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { loginUser, type AdvaUser } from "../api";
import { captureDeviceLocation } from "../utils/deviceLocation";
import { useError } from "./ErrorContext";
import { useLoad } from "./LoadContext";

interface UserContextValue {
  user: AdvaUser | null;
  isSignedIn: boolean;
  signIn: (username: string, password: string) => Promise<boolean>;
  signOut: () => void;
}

const UserContext = createContext<UserContextValue | null>(null);
const userStorageKey = "adva-user";
const signInLoadKey = "signIn";
const hamalUsername = "hamal";
const hamalPassword = "123";

// Only a חמ"ל operator (auth_level 0) may open this dashboard.
const HAMAL_AUTH_LEVEL = 0;
const notHamalMessage = 'למשתמש זה אין הרשאת חמ"ל (רמה 0).';

function isHamalUser(user: AdvaUser | null): user is AdvaUser {
  return Boolean(user?.id && user?.username && user.auth_level === HAMAL_AUTH_LEVEL);
}

export function readStoredUser(): AdvaUser | null {
  const stored = localStorage.getItem(userStorageKey);
  if (!stored) {
    return null;
  }
  try {
    const user = JSON.parse(stored) as AdvaUser;
    if (!isHamalUser(user)) {
      return null;
    }
    return user;
  } catch {
    return null;
  }
}

function storeUser(user: AdvaUser) {
  localStorage.setItem(userStorageKey, JSON.stringify(user));
}

function clearStoredUser() {
  localStorage.removeItem(userStorageKey);
}

export function UserProvider({ children }: { children: ReactNode }) {
  const { setError, clearError } = useError();
  const { startLoading, stopLoading } = useLoad();
  const [user, setUser] = useState<AdvaUser | null>(null);

  const signIn = useCallback(
    async (username: string, password: string) => {
      clearError();
      startLoading(signInLoadKey);
      try {
        const nextUser = await loginUser({ username, password });
        if (!isHamalUser(nextUser)) {
          setError(notHamalMessage);
          return false;
        }
        storeUser(nextUser);
        setUser(nextUser);
        void captureDeviceLocation();
        return true;
      } catch (loginError) {
        setError((loginError as Error).message || "ההתחברות נכשלה.");
        return false;
      } finally {
        stopLoading(signInLoadKey);
      }
    },
    [clearError, setError, startLoading, stopLoading],
  );

  useEffect(() => {
    void signIn(hamalUsername, hamalPassword);
  }, [signIn]);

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
