import { useState } from "react";
import { ScrollView, StyleSheet } from "react-native";
import * as Linking from "expo-linking";
import { PermissionStatus } from "expo";
import { requestMediaLibraryPermissionsAsync } from "expo-image-picker";
import { BellRing, Images } from "lucide-react-native";
import {
  SettingsRow,
  SettingsSection,
  settingsContentStyle,
} from "@/components/settings-ui";
import { Spinner } from "@/components/ui/spinner";
import { Text } from "@/components/ui/text";
import { useColor } from "@/hooks/useColor";
import { useMediaLibraryPermission } from "@/hooks/useMediaLibraryPermission";
import { useNotificationPermission } from "@/hooks/useNotificationPermission";
import { ensureNotificationPermission } from "@/lib/notifications";

function permissionLabel(status: PermissionStatus | null): string {
  if (status === PermissionStatus.GRANTED) return "Allowed";
  if (status === PermissionStatus.DENIED) return "Not allowed";
  if (status === PermissionStatus.UNDETERMINED) return "Not requested";
  return "Unavailable";
}

export default function AppPermissionsScreen() {
  const backgroundColor = useColor("groupedBackground");
  const mutedColor = useColor("textMuted");
  const notifications = useNotificationPermission();
  const photos = useMediaLibraryPermission();
  const [updatingNotifications, setUpdatingNotifications] = useState(false);
  const [updatingPhotos, setUpdatingPhotos] = useState(false);

  const notificationsGranted = notifications.status === PermissionStatus.GRANTED;
  const photosGranted = photos.status === PermissionStatus.GRANTED;
  const notificationDetail = notificationsGranted
    ? "Alerts for work updates and test notifications."
    : notifications.canAskAgain
      ? "Tap to allow alerts for work updates."
      : "Manage alerts in your device settings.";
  const photoDetail = photosGranted
    ? "Used when you choose or replace your profile photo."
    : photos.canAskAgain
      ? "Tap to allow access so you can choose a profile photo."
      : "Manage photo access in your device settings.";

  async function handleNotificationAction() {
    setUpdatingNotifications(true);
    try {
      if (!notificationsGranted && notifications.canAskAgain) {
        await ensureNotificationPermission();
      } else {
        await Linking.openSettings();
      }
      await notifications.refresh();
    } finally {
      setUpdatingNotifications(false);
    }
  }

  async function handlePhotosAction() {
    setUpdatingPhotos(true);
    try {
      if (!photosGranted && photos.canAskAgain) {
        await requestMediaLibraryPermissionsAsync();
      } else {
        await Linking.openSettings();
      }
      await photos.refresh();
    } finally {
      setUpdatingPhotos(false);
    }
  }

  return (
    <ScrollView
      style={{ backgroundColor }}
      contentContainerStyle={[settingsContentStyle, styles.content]}
    >
      <Text variant="caption" style={[styles.intro, { color: mutedColor }]}>
        OC HQ only requests the device permissions it needs. System permissions are
        controlled by your device and can be changed at any time.
      </Text>

      <SettingsSection title="Device access">
        <SettingsRow
          icon={BellRing}
          label="Notifications"
          detail={notificationDetail}
          value={notifications.loading ? undefined : permissionLabel(notifications.status)}
          right={notifications.loading || updatingNotifications ? <Spinner size="sm" /> : undefined}
          onPress={
            notifications.loading || updatingNotifications
              ? undefined
              : () => void handleNotificationAction()
          }
          showSeparator
        />
        <SettingsRow
          icon={Images}
          label="Photo library"
          detail={photoDetail}
          value={photos.loading ? undefined : permissionLabel(photos.status)}
          right={photos.loading || updatingPhotos ? <Spinner size="sm" /> : undefined}
          onPress={
            photos.loading || updatingPhotos
              ? undefined
              : () => void handlePhotosAction()
          }
        />
      </SettingsSection>

      <Text variant="caption" style={[styles.footnote, { color: mutedColor }]}>
        If notifications are disabled, the in-app inbox still receives updates, but
        your device will not show system alerts.
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: {
    paddingTop: 12,
  },
  intro: {
    fontSize: 15,
    lineHeight: 21,
    paddingHorizontal: 12,
  },
  footnote: {
    fontSize: 14,
    lineHeight: 20,
    paddingHorizontal: 12,
  },
});
