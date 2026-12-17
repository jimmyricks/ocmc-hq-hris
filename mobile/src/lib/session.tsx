import {
  createContext,
  use,
  useCallback,
  useEffect,
  useState,
  type PropsWithChildren,
} from "react";
import * as SecureStore from "expo-secure-store";
import {
  getAccessToken,
  refreshAccessToken,
  setAccessToken,
  setSessionExpiredHandler,
} from "@/api/client";
import { fetchMe, login, logout } from "@/api/auth";
import type { User } from "@/api/types";

const TOKEN_KEY = "oc_hq.access_token";
const USER_KEY = "oc_hq.user";

export type SessionStatus = "loading" | "signed-in" | "signed-out";

interface SessionState {
  status: SessionStatus;
  user: User | null;
}

interface SessionContextValue extends SessionState {
  signIn: (username: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
}

const SessionContext = createContext<SessionContextValue | null>(null);

export function useSession(): SessionContextValue {
  const value = use(SessionContext);
  if (!value) {
    throw new Error("useSession must be wrapped in a <SessionProvider />");
  }
  return value;
}

async function readStoredSession(): Promise<{ token: string | null; user: User | null }> {
  try {
    const [token, rawUser] = await Promise.all([
      SecureStore.getItemAsync(TOKEN_KEY),
      SecureStore.getItemAsync(USER_KEY),
    ]);
    return { token, user: rawUser ? (JSON.parse(rawUser) as User) : null };
  } catch {
    return { token: null, user: null };
  }
}

async function clearStoredSession(): Promise<void> {
  await Promise.all([
    SecureStore.deleteItemAsync(TOKEN_KEY).catch(() => {}),
    SecureStore.deleteItemAsync(USER_KEY).catch(() => {}),
  ]);
}

export function SessionProvider({ children }: PropsWithChildren) {
  const [state, setState] = useState<SessionState>({ status: "loading", user: null });

  const applyUser = useCallback(async (user: User, token: string) => {
    setAccessToken(token);
    await Promise.all([
      SecureStore.setItemAsync(TOKEN_KEY, token).catch(() => {}),
      SecureStore.setItemAsync(USER_KEY, JSON.stringify(user)).catch(() => {}),
    ]);
    setState({ status: "signed-in", user });
  }, []);

  const signOut = useCallback(async () => {
    await logout();
    setAccessToken(null);
    await clearStoredSession();
    setState({ status: "signed-out", user: null });
  }, []);

  useEffect(() => {
    setSessionExpiredHandler(() => {
      void clearStoredSession().then(() =>
        setState({ status: "signed-out", user: null }),
      );
    });
    return () => setSessionExpiredHandler(null);
  }, []);

  useEffect(() => {
    let cancelled = false;

    async function restore() {
      const stored = await readStoredSession();

      // Prefer a fresh token from the refresh cookie; fall back to the
      // stored access token in case the native cookie store was cleared.
      if (await refreshAccessToken()) {
        try {
          const user = await fetchMe();
          const token = getAccessToken();
          if (!cancelled && token) await applyUser(user, token);
          return;
        } catch {
          // Refresh cookie was valid but /me failed; try the stored path.
        }
      }

      if (stored.token) {
        setAccessToken(stored.token);
        try {
          const user = await fetchMe();
          if (!cancelled) {
            setState({ status: "signed-in", user });
            await Promise.all([
              SecureStore.setItemAsync(TOKEN_KEY, stored.token).catch(() => {}),
              SecureStore.setItemAsync(USER_KEY, JSON.stringify(user)).catch(() => {}),
            ]);
          }
          return;
        } catch {
          // Stored token is expired or invalid.
        }
      }

      if (!cancelled) {
        setAccessToken(null);
        await clearStoredSession();
        setState({ status: "signed-out", user: null });
      }
    }

    void restore();
    return () => {
      cancelled = true;
    };
  }, [applyUser]);

  const signIn = useCallback(
    async (username: string, password: string) => {
      const res = await login(username, password);
      await applyUser(res.user, res.access_token);
    },
    [applyUser],
  );

  const value: SessionContextValue = {
    ...state,
    signIn,
    signOut,
  };

  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}
