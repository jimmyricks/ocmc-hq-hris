import { useEffect, useState } from "react";
import {
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
} from "react-native";
import { router, useLocalSearchParams } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { ScreenHeader } from "@/components/screen-header";
import { settingsContentStyle } from "@/components/settings-ui";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";
import { getProfile, updateProfile, type ProfileUpdateBody } from "@/api/profile";
import { ApiError } from "@/api/client";
import {
  isEditableProfileField,
  profileFieldConfigs,
} from "@/lib/profile-fields";

function validEmail(value: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
}

export default function ProfileFieldEditorScreen() {
  const backgroundColor = useColor("background");
  const mutedColor = useColor("textMuted");
  const insets = useSafeAreaInsets();
  const params = useLocalSearchParams<{ field?: string | string[] }>();
  const rawField = Array.isArray(params.field) ? params.field[0] : params.field;
  const config = isEditableProfileField(rawField)
    ? profileFieldConfigs[rawField]
    : null;

  const [loading, setLoading] = useState(Boolean(config));
  const [loadError, setLoadError] = useState<string | null>(null);
  const [value, setValue] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!config) return;

    let cancelled = false;
    getProfile()
      .then((profile) => {
        if (cancelled) return;
        const currentValue = profile[config.field];
        setValue(typeof currentValue === "string" ? currentValue : "");
        setLoadError(null);
      })
      .catch((e) => {
        if (cancelled) return;
        setLoadError(e instanceof ApiError ? e.message : "Could not load your profile.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [config]);

  async function handleSave() {
    if (!config) return;

    const trimmed = value.trim();
    if (config.required && !trimmed) {
      setError(`${config.label} is required.`);
      return;
    }
    if (config.field === "email" && trimmed && !validEmail(trimmed)) {
      setError("Enter a valid email address.");
      return;
    }

    setSaving(true);
    setError(null);
    try {
      const body = {
        [config.field]: trimmed || null,
      } as ProfileUpdateBody;
      await updateProfile(body);
      router.back();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not save this field.");
    } finally {
      setSaving(false);
    }
  }

  if (!config) {
    return (
      <View style={[styles.center, { backgroundColor }]}>
        <Text variant="caption" style={styles.centerText}>
          This profile field is not editable.
        </Text>
        <Button onPress={() => router.back()}>Go back</Button>
      </View>
    );
  }

  return (
    <KeyboardAvoidingView
      style={[styles.screen, { backgroundColor }]}
      behavior={Platform.OS === "ios" ? "padding" : undefined}
    >
      <ScreenHeader title={config.title} back backgroundColor={backgroundColor} />
      <ScrollView
        contentContainerStyle={[settingsContentStyle, styles.content]}
        keyboardShouldPersistTaps="handled"
      >
        <Text variant="caption" style={[styles.description, { color: mutedColor }]}>
          {config.description}
        </Text>

        {loading ? (
          <View style={styles.loadingBox}>
            <Spinner />
          </View>
        ) : loadError ? (
          <View style={styles.loadingBox}>
            <Text variant="caption" style={styles.centerText}>
              {loadError}
            </Text>
            <Button variant="ghost" onPress={() => router.back()}>
              Go back
            </Button>
          </View>
        ) : (
          <Input
            label={config.label}
            value={value}
            onChangeText={(text) => {
              setValue(text);
              if (error) setError(null);
            }}
            error={error ?? undefined}
            placeholder={config.placeholder}
            variant="outline"
            labelPosition="stacked"
            autoFocus
            editable={!saving}
            returnKeyType="done"
            onSubmitEditing={() => void handleSave()}
            {...config.inputProps}
          />
        )}
      </ScrollView>

      {!loading && !loadError ? (
        <View
          style={[
            styles.footer,
            {
              paddingBottom: Math.max(insets.bottom, 16),
            },
          ]}
        >
          <Button
            onPress={() => void handleSave()}
            loading={saving}
            disabled={saving}
          >
            Save
          </Button>
        </View>
      ) : null}
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
  },
  center: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
    gap: 12,
  },
  centerText: {
    fontSize: 15,
    textAlign: "center",
  },
  content: {
    paddingTop: 12,
    gap: 18,
  },
  description: {
    fontSize: 15,
    lineHeight: 21,
  },
  loadingBox: {
    minHeight: 120,
    alignItems: "center",
    justifyContent: "center",
    gap: 12,
  },
  footer: {
    paddingHorizontal: 16,
    paddingTop: 10,
  },
});
