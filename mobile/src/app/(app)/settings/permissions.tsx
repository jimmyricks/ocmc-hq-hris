import { useEffect, useState } from "react";
import { ScrollView, StyleSheet } from "react-native";
import {
  SettingsRow,
  SettingsSection,
  settingsContentStyle,
} from "@/components/settings-ui";
import { Spinner } from "@/components/ui/spinner";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";
import { getProfile, type Profile } from "@/api/profile";
import { ApiError } from "@/api/client";

function roleLabel(code: string): string {
  return code
    .split(/[_-]/)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export default function PermissionsScreen() {
  const backgroundColor = useColor("groupedBackground");
  const mutedColor = useColor("textMuted");
  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    getProfile()
      .then((p) => {
        if (!cancelled) setProfile(p);
      })
      .catch((e) => {
        if (!cancelled) {
          setError(e instanceof ApiError ? e.message : "Could not load your permissions.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) {
    return (
      <View style={[styles.center, { backgroundColor }]}>
        <Spinner size="lg" />
      </View>
    );
  }

  if (error || !profile) {
    return (
      <View style={[styles.center, { backgroundColor }]}>
        <Text variant="caption" style={{ fontSize: 15, textAlign: "center", marginBottom: 12 }}>
          {error ?? "Could not load your permissions."}
        </Text>
      </View>
    );
  }

  const roles = profile.roles ?? [];
  const roleSummary = roles.length > 0 ? roles.map(roleLabel).join(", ") : "No roles assigned";

  return (
    <ScrollView
      style={{ backgroundColor }}
      contentContainerStyle={[settingsContentStyle, styles.content]}
    >
      <SettingsSection
        title="Roles"
        footer="Your access is determined by the roles assigned to your account."
      >
        <SettingsRow
          label="Assigned roles"
          detail={roleSummary}
          showChevron={false}
        />
      </SettingsSection>

      <SettingsSection title="Employee details">
        <SettingsRow
          label="Department"
          detail={profile.department || "Not set"}
          showChevron={false}
          showSeparator
        />
        <SettingsRow
          label="Site"
          detail={profile.site || "Not set"}
          showChevron={false}
          showSeparator
        />
        <SettingsRow
          label="Employee ID"
          detail={profile.employee_id || "Not set"}
          showChevron={false}
        />
      </SettingsSection>

      <Text variant="caption" style={[styles.footer, { color: mutedColor }]}>
        Contact an administrator to change your roles or access.
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  center: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
  },
  content: {
    paddingTop: 12,
  },
  footer: {
    fontSize: 14,
    lineHeight: 20,
    paddingHorizontal: 12,
  },
});
