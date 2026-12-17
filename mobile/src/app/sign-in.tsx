import { useState } from "react";
import { KeyboardAvoidingView, Platform, ScrollView, StyleSheet, View } from "react-native";
import { router } from "expo-router";
import { Button } from "@/components/ui/button";
import { GroupedInput, GroupedInputItem } from "@/components/ui/input";
import { Text } from "@/components/ui/text";
import { useColor } from "@/hooks/useColor";
import { useSession } from "@/lib/session";
import { quickLoginGroups, type QuickLoginAccount } from "@/lib/quick-login";
import { ApiError } from "@/api/client";

export default function SignIn() {
  const { signIn } = useSession();
  const background = useColor("background");
  const muted = useColor("textMuted");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function signInWith(user: string, pass: string) {
    setSubmitting(true);
    setError(null);
    try {
      await signIn(user, pass);
      router.replace("/");
    } catch (e) {
      setError(
        e instanceof ApiError
          ? e.message
          : "Sign in failed. Check your connection and try again.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  function handleSubmit() {
    if (!username.trim() || !password) {
      setError("Enter your username and password.");
      return;
    }
    void signInWith(username.trim(), password);
  }

  function handleQuickLogin(account: QuickLoginAccount) {
    setUsername(account.username);
    setPassword(account.password);
    void signInWith(account.username, account.password);
  }

  return (
    <KeyboardAvoidingView
      style={[styles.container, { backgroundColor: background }]}
      behavior={Platform.OS === "ios" ? "padding" : undefined}
    >
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        keyboardShouldPersistTaps="handled"
      >
        <View style={styles.header}>
          <Text variant="heading">OC HQ</Text>
          <Text variant="caption" style={{ color: muted }}>
            Sign in to continue
          </Text>
        </View>

        <GroupedInput title="Account">
          <GroupedInputItem
            label="Username"
            placeholder="Username or email"
            value={username}
            onChangeText={setUsername}
            autoCapitalize="none"
            autoCorrect={false}
            autoComplete="username"
            textContentType="username"
            editable={!submitting}
            returnKeyType="next"
          />
          <GroupedInputItem
            label="Password"
            placeholder="Password"
            value={password}
            onChangeText={setPassword}
            secureTextEntry
            autoComplete="password"
            textContentType="password"
            editable={!submitting}
            returnKeyType="go"
            onSubmitEditing={handleSubmit}
          />
        </GroupedInput>

        {error ? (
          <Text style={styles.error}>{error}</Text>
        ) : null}

        <Button onPress={handleSubmit} loading={submitting} disabled={submitting}>
          Sign in
        </Button>

        {quickLoginGroups.length > 0 ? (
          <View style={styles.quickLogin}>
            <Text variant="subtitle">Quick login</Text>
            <Text variant="caption" style={{ color: muted }}>
              Development account shortcuts.
            </Text>
            {quickLoginGroups.map((group) => (
              <View key={group.label} style={styles.quickLoginGroup}>
                <Text variant="caption" style={styles.quickLoginGroupLabel}>
                  {group.label}
                </Text>
                {group.accounts.map((account) => (
                  <Button
                    key={account.username}
                    variant="ghost"
                    size="sm"
                    disabled={submitting || !account.password}
                    onPress={() => handleQuickLogin(account)}
                    style={styles.quickLoginButton}
                  >
                    <View style={styles.quickLoginButtonInner}>
                      <Text variant="body" style={styles.quickLoginButtonLabel} numberOfLines={1}>
                        {account.label}
                      </Text>
                      <Text variant="caption" style={styles.quickLoginButtonDetail} numberOfLines={1}>
                        {account.detail ?? account.username}
                      </Text>
                    </View>
                  </Button>
                ))}
              </View>
            ))}
          </View>
        ) : null}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    justifyContent: "center",
    padding: 24,
    gap: 20,
  },
  header: {
    gap: 4,
    marginBottom: 8,
  },
  error: {
    color: "#dc2626",
    fontSize: 14,
    textAlign: "center",
  },
  quickLogin: {
    gap: 12,
    marginTop: 8,
  },
  quickLoginGroup: {
    gap: 8,
  },
  quickLoginGroupLabel: {
    fontWeight: "600",
    color: "#374151",
  },
  quickLoginButton: {
    justifyContent: "flex-start",
  },
  quickLoginButtonInner: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  quickLoginButtonLabel: {
    flexShrink: 1,
    fontWeight: "500",
  },
  quickLoginButtonDetail: {
    flexShrink: 1,
    textAlign: "right",
  },
});
