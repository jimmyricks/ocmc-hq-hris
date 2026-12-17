import { useCallback, useMemo, useState } from "react";
import { ScrollView, StyleSheet } from "react-native";
import Constants from "expo-constants";
import { router, useFocusEffect } from "expo-router";
import {
  Bell,
  Info,
  KeyRound,
  LogOut,
  Moon,
  ShieldCheck,
} from "lucide-react-native";
import { ScreenHeader } from "@/components/screen-header";
import {
  SettingsGroup,
  SettingsRow,
  SettingsSection,
  settingsContentStyle,
} from "@/components/settings-ui";
import { ActionSheet } from "@/components/ui/action-sheet";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";
import { BORDER_RADIUS } from "@/theme/globals";
import { useBottomTabOverflow } from "@/hooks/useBottomTabOverflow";
import { useModeToggle } from "@/hooks/useModeToggle";
import { API_BASE_URL } from "@/api/config";
import { getProfile, type Profile } from "@/api/profile";
import { useSession } from "@/lib/session";

function absoluteApiUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path;
  return `${API_BASE_URL}${path.startsWith("/") ? path : `/${path}`}`;
}

export default function SettingsScreen() {
  const backgroundColor = useColor("groupedBackground");
  const secondarySurfaceColor = useColor("input");
  const textColor = useColor("text");
  const { signOut, user } = useSession();
  const tabOverflow = useBottomTabOverflow();
  const { mode, setMode } = useModeToggle();
  const [profile, setProfile] = useState<Profile | null>(null);
  const [themeSheetVisible, setThemeSheetVisible] = useState(false);
  const [signOutSheetVisible, setSignOutSheetVisible] = useState(false);

  useFocusEffect(
    useCallback(() => {
      let cancelled = false;
      getProfile()
        .then((value) => {
          if (!cancelled) setProfile(value);
        })
        .catch(() => {});
      return () => {
        cancelled = true;
      };
    }, []),
  );

  const displayName = profile?.full_name || user?.full_name || user?.username || "Account";
  const avatarUrl = profile?.avatar_url ? absoluteApiUrl(profile.avatar_url) : null;
  const initials = displayName
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join("");
  const version = Constants.expoConfig?.version ?? "Unknown";
  const appearanceLabel = mode.charAt(0).toUpperCase() + mode.slice(1);
  const closeThemeSheet = useCallback(() => setThemeSheetVisible(false), []);
  const closeSignOutSheet = useCallback(() => setSignOutSheetVisible(false), []);
  const themeOptions = useMemo(
    () => [
      { title: "System", onPress: () => setMode("system") },
      { title: "Light", onPress: () => setMode("light") },
      { title: "Dark", onPress: () => setMode("dark") },
    ],
    [setMode],
  );
  const signOutOptions = useMemo(
    () => [
      {
        title: "Sign out",
        destructive: true,
        onPress: () => {
          void signOut();
        },
      },
    ],
    [signOut],
  );

  return (
    <View style={[styles.screen, { backgroundColor }]}>
      <ScreenHeader title="Settings" backgroundColor={backgroundColor} />
      <ScrollView contentContainerStyle={[settingsContentStyle, styles.content, { paddingBottom: 40 + tabOverflow }]}>
        <View style={styles.hero}>
          <Avatar size={96}>
            {avatarUrl ? <AvatarImage source={{ uri: avatarUrl }} /> : null}
            <AvatarFallback textStyle={styles.avatarText}>
              {initials || "?"}
            </AvatarFallback>
          </Avatar>
          <Text style={styles.heroName} numberOfLines={1}>
            {displayName}
          </Text>
          <Button
            variant="secondary"
            size="sm"
            style={{ ...styles.profileButton, backgroundColor: secondarySurfaceColor }}
            textStyle={{ ...styles.profileButtonText, color: textColor }}
            onPress={() => router.push("/settings/profile")}
          >
            View profile
          </Button>
        </View>

        <SettingsSection title="Your account">
          <SettingsRow
            icon={KeyRound}
            label="Access and roles"
            onPress={() => router.push("/settings/permissions")}
          />
        </SettingsSection>

        <SettingsSection title="Preferences">
          <SettingsRow
            icon={Moon}
            label="Appearance"
            value={appearanceLabel}
            onPress={() => setThemeSheetVisible(true)}
            showSeparator
          />
          <SettingsRow
            icon={Bell}
            label="Notifications"
            onPress={() => router.push("/settings/notification-preferences")}
          />
        </SettingsSection>

        <SettingsSection title="Device">
          <SettingsRow
            icon={ShieldCheck}
            label="App permissions"
            onPress={() => router.push("/settings/app-permissions")}
          />
        </SettingsSection>

        <SettingsSection title="About">
          <SettingsRow
            icon={Info}
            label="Version"
            value={version}
            showChevron={false}
          />
        </SettingsSection>

        <SettingsGroup>
          <SettingsRow
            icon={LogOut}
            label="Sign out"
            destructive
            onPress={() => setSignOutSheetVisible(true)}
            showChevron={false}
          />
        </SettingsGroup>
      </ScrollView>

      <ActionSheet
        visible={themeSheetVisible}
        onClose={closeThemeSheet}
        title="Appearance"
        message="Choose how OC HQ looks on this device."
        options={themeOptions}
      />

      <ActionSheet
        visible={signOutSheetVisible}
        onClose={closeSignOutSheet}
        title="Sign out?"
        message="You will need to sign in again to use OC HQ."
        options={signOutOptions}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
  },
  content: {
    paddingTop: 8,
  },
  hero: {
    alignItems: "center",
    paddingTop: 4,
    paddingBottom: 4,
    gap: 6,
  },
  avatarText: {
    fontSize: 30,
    fontWeight: "700",
  },
  heroName: {
    fontSize: 24,
    fontWeight: "700",
    marginTop: 6,
  },
  profileButton: {
    height: 34,
    borderRadius: BORDER_RADIUS,
    paddingHorizontal: 18,
    marginTop: 6,
  },
  profileButtonText: {
    fontSize: 15,
    fontWeight: "700",
  },
});
