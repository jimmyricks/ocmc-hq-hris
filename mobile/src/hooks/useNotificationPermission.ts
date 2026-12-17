import { useCallback, useEffect, useState } from "react";
import { AppState } from "react-native";
import { PermissionStatus } from "expo";
import { getPermissionsAsync } from "expo-notifications";

export interface NotificationPermissionState {
  status: PermissionStatus | null;
  canAskAgain: boolean;
  loading: boolean;
  refresh: () => Promise<void>;
}

export function useNotificationPermission(): NotificationPermissionState {
  const [status, setStatus] = useState<PermissionStatus | null>(null);
  const [canAskAgain, setCanAskAgain] = useState(true);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    try {
      const permission = await getPermissionsAsync();
      setStatus(permission.status);
      setCanAskAgain(permission.canAskAgain);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
    const subscription = AppState.addEventListener("change", (state) => {
      if (state === "active") void refresh();
    });
    return () => subscription.remove();
  }, [refresh]);

  return { status, canAskAgain, loading, refresh };
}

export { PermissionStatus };
