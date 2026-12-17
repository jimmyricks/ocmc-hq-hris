import { useCallback, useState } from "react";
import { Pressable, ScrollView, StyleSheet } from "react-native";
import * as ImagePicker from "expo-image-picker";
import { ImageManipulator, SaveFormat } from "expo-image-manipulator";
import { router, useFocusEffect } from "expo-router";
import { Images, KeyRound, Trash2, X } from "lucide-react-native";
import { ScreenHeader } from "@/components/screen-header";
import {
  SettingsRow,
  SettingsSection,
  settingsContentStyle,
} from "@/components/settings-ui";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { BottomSheet } from "@/components/ui/bottom-sheet";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";
import { BORDER_RADIUS } from "@/theme/globals";
import {
  deleteProfileAvatar,
  getProfile,
  updatePassword,
  uploadProfileAvatar,
  type AvatarUploadAsset,
  type Profile,
} from "@/api/profile";
import { API_BASE_URL } from "@/api/config";
import { ApiError } from "@/api/client";
import type { EditableProfileField } from "@/lib/profile-fields";

function errorMessage(e: unknown, fallback: string): string {
  return e instanceof ApiError ? e.message : fallback;
}

function absoluteApiUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path;
  return `${API_BASE_URL}${path.startsWith("/") ? path : `/${path}`}`;
}

function valueOrNotSet(value: string | null | undefined): string {
  return value?.trim() || "Not set";
}

async function compressedAvatarAsset(uri: string): Promise<AvatarUploadAsset> {
  const context = ImageManipulator.manipulate(uri);
  context.resize({ width: 512 });
  const rendered = await context.renderAsync();
  try {
    const output = await rendered.saveAsync({
      compress: 0.82,
      format: SaveFormat.JPEG,
    });
    return {
      uri: output.uri,
      fileName: `profile-${Date.now()}.jpg`,
      mimeType: "image/jpeg",
    };
  } finally {
    context.release();
    rendered.release();
  }
}

function SheetHeader({
  title,
  onClose,
  onDone,
  loading,
}: {
  title: string;
  onClose: () => void;
  onDone?: () => void;
  loading: boolean;
}) {
  const mutedColor = useColor("textMuted");
  const borderColor = useColor("border");

  return (
    <View style={[styles.sheetHeader, { borderBottomColor: borderColor }]}>
      <View style={styles.sheetHeaderSide}>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel={`Close ${title}`}
          onPress={onClose}
          hitSlop={10}
          style={styles.sheetCloseButton}
        >
          <X size={23} color={mutedColor} />
        </Pressable>
      </View>
      <Text style={styles.sheetTitle} numberOfLines={1}>
        {title}
      </Text>
      <View style={[styles.sheetHeaderSide, styles.sheetHeaderRight]}>
        {onDone ? (
          <Button
            variant="ghost"
            size="sm"
            onPress={onDone}
            loading={loading}
            disabled={loading}
          >
            Done
          </Button>
        ) : null}
      </View>
    </View>
  );
}

export default function ProfileScreen() {
  const backgroundColor = useColor("groupedBackground");
  const errorColor = useColor("error");
  const successColor = useColor("green");
  const secondarySurfaceColor = useColor("input");
  const textColor = useColor("text");

  const [profile, setProfile] = useState<Profile | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [avatarSheetVisible, setAvatarSheetVisible] = useState(false);
  const [savingAvatar, setSavingAvatar] = useState(false);
  const [avatarError, setAvatarError] = useState<string | null>(null);
  const [pickingPhoto, setPickingPhoto] = useState(false);

  const [passwordSheetVisible, setPasswordSheetVisible] = useState(false);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [savingPassword, setSavingPassword] = useState(false);
  const [passwordError, setPasswordError] = useState<string | null>(null);

  const loadProfile = useCallback(
    () =>
      getProfile()
        .then((value) => {
          setProfile(value);
          setLoadError(null);
        })
        .catch((e) => {
          setLoadError(errorMessage(e, "Could not load your profile."));
        })
        .finally(() => setLoading(false)),
    [],
  );

  useFocusEffect(
    useCallback(() => {
      void loadProfile();
    }, [loadProfile]),
  );

  function handleRetry() {
    setLoading(true);
    setLoadError(null);
    void loadProfile();
  }

  function openAvatarEditor() {
    setAvatarError(null);
    setNotice(null);
    setAvatarSheetVisible(true);
  }

  function closeAvatarEditor() {
    if (!savingAvatar && !pickingPhoto) setAvatarSheetVisible(false);
  }

  function openFieldEditor(field: EditableProfileField) {
    router.push({
      pathname: "/settings/profile/edit",
      params: { field },
    });
  }

  function openPasswordEditor() {
    setCurrentPassword("");
    setNewPassword("");
    setConfirmPassword("");
    setPasswordError(null);
    setNotice(null);
    setPasswordSheetVisible(true);
  }

  function closePasswordEditor() {
    if (!savingPassword) setPasswordSheetVisible(false);
  }

  async function handleChoosePhoto() {
    setAvatarError(null);
    setPickingPhoto(true);
    try {
      const permission = await ImagePicker.requestMediaLibraryPermissionsAsync();
      if (!permission.granted) {
        setAvatarError("Photo library permission is required to choose a profile photo.");
        return;
      }
      const result = await ImagePicker.launchImageLibraryAsync({
        mediaTypes: ["images"],
        allowsEditing: true,
        aspect: [1, 1],
        quality: 0.9,
      });
      if (result.canceled || !result.assets[0]) return;

      const asset = await compressedAvatarAsset(result.assets[0].uri);
      const updated = await uploadProfileAvatar(asset);
      setProfile(updated);
      setAvatarSheetVisible(false);
      setNotice("Profile picture updated.");
    } catch (e) {
      setAvatarError(errorMessage(e, "Could not update your profile picture."));
    } finally {
      setPickingPhoto(false);
    }
  }

  async function handleRemovePhoto() {
    setSavingAvatar(true);
    setAvatarError(null);
    try {
      const updated = await deleteProfileAvatar();
      setProfile(updated);
      setAvatarSheetVisible(false);
      setNotice("Profile picture removed.");
    } catch (e) {
      setAvatarError(errorMessage(e, "Could not remove your profile picture."));
    } finally {
      setSavingAvatar(false);
    }
  }

  async function handleSavePassword() {
    if (!currentPassword || !newPassword) {
      setPasswordError("Enter your current and new password.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setPasswordError("New passwords do not match.");
      return;
    }

    setSavingPassword(true);
    setPasswordError(null);
    try {
      await updatePassword({
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      setPasswordSheetVisible(false);
      setNotice("Password updated. Sign in again on all devices.");
    } catch (e) {
      setPasswordError(errorMessage(e, "Could not update your password."));
    } finally {
      setSavingPassword(false);
    }
  }

  if (loading) {
    return (
      <View style={[styles.center, { backgroundColor }]}>
        <Spinner size="lg" />
      </View>
    );
  }

  if (loadError || !profile) {
    return (
      <View style={[styles.center, { backgroundColor }]}>
        <Text variant="caption" style={styles.loadErrorText}>
          {loadError ?? "Could not load your profile."}
        </Text>
        <Button onPress={handleRetry}>Try again</Button>
      </View>
    );
  }

  const displayName = profile.full_name || profile.username;
  const initials = displayName
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join("");
  const savedAvatarUrl = profile.avatar_url ? absoluteApiUrl(profile.avatar_url) : null;
  const hasWorkDetails = Boolean(profile.employee_id || profile.department || profile.site);

  return (
    <View style={[styles.screen, { backgroundColor }]}>
      <ScreenHeader title="Profile" back backgroundColor={backgroundColor} />
      <ScrollView contentContainerStyle={[settingsContentStyle, styles.content]}>
        <View style={styles.hero}>
          <Avatar size={92}>
            {savedAvatarUrl ? <AvatarImage source={{ uri: savedAvatarUrl }} /> : null}
            <AvatarFallback textStyle={styles.heroAvatarText}>
              {initials || "?"}
            </AvatarFallback>
          </Avatar>
          <Text style={styles.heroName} numberOfLines={1}>
            {displayName}
          </Text>
          <Text variant="caption" style={styles.heroEmail} numberOfLines={1}>
            {profile.email}
          </Text>
          <Button
            variant="secondary"
            size="sm"
            style={{ ...styles.profileButton, backgroundColor: secondarySurfaceColor }}
            textStyle={{ ...styles.profileButtonText, color: textColor }}
            onPress={openAvatarEditor}
          >
            Update profile picture
          </Button>
        </View>

        {notice ? (
          <Text variant="caption" style={[styles.notice, { color: successColor }]}>
            {notice}
          </Text>
        ) : null}

        <SettingsSection title="Personal information">
          <SettingsRow
            label="Full name"
            detail={valueOrNotSet(profile.full_name)}
            onPress={() => openFieldEditor("full_name")}
            showSeparator
          />
          <SettingsRow
            label="First name"
            detail={valueOrNotSet(profile.first_name)}
            onPress={() => openFieldEditor("first_name")}
            showSeparator
          />
          <SettingsRow
            label="Last name"
            detail={valueOrNotSet(profile.last_name)}
            onPress={() => openFieldEditor("last_name")}
            showSeparator
          />
          <SettingsRow
            label="Nickname"
            detail={valueOrNotSet(profile.nickname)}
            onPress={() => openFieldEditor("nickname")}
          />
        </SettingsSection>

        <SettingsSection title="Contact information">
          <SettingsRow
            label="Email address"
            detail={valueOrNotSet(profile.email)}
            onPress={() => openFieldEditor("email")}
            showSeparator
          />
          <SettingsRow
            label="Contact number"
            detail={valueOrNotSet(profile.contact_number)}
            onPress={() => openFieldEditor("contact_number")}
          />
        </SettingsSection>

        {hasWorkDetails ? (
          <SettingsSection title="Work information">
            <SettingsRow
              label="Employee ID"
              detail={valueOrNotSet(profile.employee_id)}
              showChevron={false}
              showSeparator
            />
            <SettingsRow
              label="Department"
              detail={valueOrNotSet(profile.department)}
              showChevron={false}
              showSeparator
            />
            <SettingsRow
              label="Site"
              detail={valueOrNotSet(profile.site)}
              showChevron={false}
            />
          </SettingsSection>
        ) : null}

        <SettingsSection title="Account">
          <SettingsRow
            label="Username"
            detail={valueOrNotSet(profile.username)}
            showChevron={false}
          />
        </SettingsSection>

        <SettingsSection title="Security">
          <SettingsRow
            icon={KeyRound}
            label="Password"
            detail="Change your sign-in password"
            onPress={openPasswordEditor}
          />
        </SettingsSection>
      </ScrollView>

      <BottomSheet
        isVisible={avatarSheetVisible}
        onClose={closeAvatarEditor}
        snapPoints={[0.46]}
        hideHandle
        disablePanGesture
        enableBackdropDismiss={!savingAvatar && !pickingPhoto}
        header={
          <SheetHeader
            title="Update profile picture"
            onClose={closeAvatarEditor}
            loading={savingAvatar || pickingPhoto}
          />
        }
      >
        <View style={styles.sheetContent}>
          <Text variant="caption" style={styles.sheetDescription}>
            Your profile picture appears beside your work across OC HQ.
          </Text>

          <View style={styles.avatarActionsList}>
            <Button
              icon={Images}
              onPress={() => void handleChoosePhoto()}
              loading={pickingPhoto}
              disabled={pickingPhoto || savingAvatar}
            >
              Choose from gallery
            </Button>
            {savedAvatarUrl ? (
              <Button
                variant="destructive"
                icon={Trash2}
                onPress={() => void handleRemovePhoto()}
                loading={savingAvatar}
                disabled={pickingPhoto || savingAvatar}
              >
                Remove current photo
              </Button>
            ) : null}
            <Text variant="caption" style={styles.avatarHint}>
              Photos are cropped square and uploaded immediately.
            </Text>
          </View>

          {avatarError ? (
            <Text variant="caption" style={[styles.sheetError, { color: errorColor }]}>
              {avatarError}
            </Text>
          ) : null}
        </View>
      </BottomSheet>

      <BottomSheet
        isVisible={passwordSheetVisible}
        onClose={closePasswordEditor}
        snapPoints={[0.82]}
        hideHandle
        disablePanGesture
        enableBackdropDismiss={!savingPassword}
        header={
          <SheetHeader
            title="Change password"
            onClose={closePasswordEditor}
            onDone={() => void handleSavePassword()}
            loading={savingPassword}
          />
        }
      >
        <View style={styles.sheetContent}>
          <Text variant="caption" style={styles.sheetDescription}>
            Use a strong password that you do not reuse anywhere else.
          </Text>
          <View style={styles.passwordFields}>
            <Input
              label="Current password"
              value={currentPassword}
              onChangeText={setCurrentPassword}
              secureTextEntry
              variant="outline"
              labelPosition="stacked"
            />
            <Input
              label="New password"
              value={newPassword}
              onChangeText={setNewPassword}
              secureTextEntry
              variant="outline"
              labelPosition="stacked"
            />
            <Input
              label="Confirm new password"
              value={confirmPassword}
              onChangeText={setConfirmPassword}
              secureTextEntry
              variant="outline"
              labelPosition="stacked"
            />
          </View>
          {passwordError ? (
            <Text variant="caption" style={[styles.sheetError, { color: errorColor }]}>
              {passwordError}
            </Text>
          ) : null}
        </View>
      </BottomSheet>
    </View>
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
  loadErrorText: {
    fontSize: 15,
    textAlign: "center",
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
  heroAvatarText: {
    fontSize: 26,
    fontWeight: "700",
  },
  heroName: {
    fontSize: 24,
    fontWeight: "700",
    marginTop: 4,
  },
  heroEmail: {
    fontSize: 15,
    marginBottom: 6,
  },
  notice: {
    fontSize: 14,
    textAlign: "center",
  },
  sheetHeader: {
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: 12,
    paddingTop: 8,
    paddingBottom: 10,
    borderBottomWidth: StyleSheet.hairlineWidth,
  },
  sheetHeaderSide: {
    width: 72,
    alignItems: "flex-start",
  },
  sheetHeaderRight: {
    alignItems: "flex-end",
  },
  sheetCloseButton: {
    width: 40,
    height: 40,
    alignItems: "center",
    justifyContent: "center",
  },
  sheetTitle: {
    flex: 1,
    fontSize: 18,
    fontWeight: "700",
    textAlign: "center",
  },
  sheetContent: {
    gap: 18,
  },
  sheetDescription: {
    fontSize: 15,
    lineHeight: 21,
    textAlign: "center",
    paddingHorizontal: 8,
  },
  avatarActionsList: {
    gap: 10,
  },
  avatarHint: {
    fontSize: 14,
    textAlign: "center",
  },
  sheetError: {
    fontSize: 14,
    textAlign: "center",
  },
  passwordFields: {
    gap: 12,
  },
});
