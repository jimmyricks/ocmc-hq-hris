import { useState } from "react";
import { ScrollView, StyleSheet } from "react-native";
import * as Linking from "expo-linking";
import { router } from "expo-router";
import { BellRing, Inbox, Send } from "lucide-react-native";
import {
  SettingsRow,
  SettingsSection,
  settingsContentStyle,
} from "@/components/settings-ui";
import { Spinner } from "@/components/ui/spinner";
import { Text } from "@/components/ui/text";
import { useColor } from "@/hooks/useColor";
import {
  PermissionStatus,
  useNotificationPermission,
} from "@/hooks/useNotificationPermission";
import { ensureNotificationPermission, sendLocalNotification } from "@/lib/notifications";

function permissionLabel(status: PermissionStatus | null): string {
  if (status === PermissionStatus.GRANTED) return "Allowed";
  if (status === PermissionStatus.DENIED) return "Not allowed";
  if (status === PermissionStatus.UNDETERMINED) return "Not requested";
  return "Unavailable";
}

export default function NotificationPreferencesScreen() {
  const backgroundColor = useColor("groupedBackground");
  const mutedColor = useColor("textMuted");
  const { status, canAskAgain, loading, refresh } = useNotificationPermission();
  const [updating, setUpdating] = useState(false);
  const [testing, setTesting] = useState(false);

  const granted = status === PermissionStatus.GRANTED;
  const systemDetail = granted
    ? "Device banners, sounds, and notification center delivery."
    : canAskAgain
      ? "Tap to allow device banners, sounds, and alerts."
      : "Manage banners, sounds, and alerts in your device settings.";

  async function handlePermissionAction() {
    setUpdating(true);
    try {
      if (!granted && canAskAgain) {
        await ensureNotificationPermission();
      } else {
        await Linking.openSettings();
      }
      await refresh();
    } finally {
      setUpdating(false);
    }
  }

  async function handleTestNotification() {
    setTesting(true);
    try {
      if (await ensureNotificationPermission()) {
        await sendLocalNotification("OC HQ", "Notifications are working — you're all set.");
      }
      await refresh();
    } finally {
      setTesting(false);
    }
  }

  return (
    <ScrollView
      style={{ backgroundColor }}
      contentContainerStyle={[settingsContentStyle, styles.content]}
    >
      <SettingsSection title="Alerts">
        <SettingsRow
          icon={BellRing}
          label="System alerts"
          detail={systemDetail}
          value={loading ? undefined : permissionLabel(status)}
          right={loading || updating ? <Spinner size="sm" /> : undefined}
          onPress={loading || updating ? undefined : () => void handlePermissionAction()}
          showSeparator={granted}
        />
        {granted ? (
          <SettingsRow
            icon={Send}
            label="Send test notification"
            detail="Check that banners and sounds are working."
            right={testing ? <Spinner size="sm" /> : undefined}
            onPress={testing ? undefined : () => void handleTestNotification()}
          />
        ) : null}
      </SettingsSection>

      <SettingsSection title="Inbox">
        <SettingsRow
          icon={Inbox}
          label="Notification inbox"
          detail="Project, task, activity, payroll, and general updates."
          onPress={() => router.push("/settings/notifications")}
        />
      </SettingsSection>

      <Text variant="caption" style={[styles.footnote, { color: mutedColor }]}>
        System permission controls device alerts. The inbox remains available inside
        OC HQ even when system alerts are off.
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: {
    paddingTop: 12,
  },
  footnote: {
    fontSize: 14,
    lineHeight: 20,
    paddingHorizontal: 12,
  },
});
