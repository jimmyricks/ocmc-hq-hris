import { useEffect, useMemo, useState } from "react";
import { StyleSheet } from "react-native";
import { BottomSheet } from "@/components/ui/bottom-sheet";
import { Button } from "@/components/ui/button";
import { Picker } from "@/components/ui/picker";
import { Select } from "@/components/ui/select";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";
import { ApiError } from "@/api/client";
import { addProjectMember, listProjectMembers } from "@/api/tasks";
import { lookupUsers, type DirectoryUser } from "@/api/users";

function errorMessage(error: unknown, fallback: string): string {
  return error instanceof ApiError ? error.message : fallback;
}

export function ProjectMembersSheet({
  projectId,
  isVisible,
  onClose,
  onAdded,
}: {
  projectId: string;
  isVisible: boolean;
  onClose: () => void;
  onAdded?: () => void;
}) {
  const [users, setUsers] = useState<DirectoryUser[]>([]);
  const [existingUserIds, setExistingUserIds] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(true);
  const [userId, setUserId] = useState("");
  const [role, setRole] = useState<"member" | "manager">("member");
  const [userError, setUserError] = useState("");
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);
  const errorColor = useColor("error");

  useEffect(() => {
    if (!isVisible) return;
    let cancelled = false;
    Promise.allSettled([
      lookupUsers({ pageSize: 100 }),
      listProjectMembers(projectId),
    ]).then(([userResult, memberResult]) => {
      if (cancelled) return;
      if (userResult.status === "fulfilled") {
        setUsers(userResult.value.filter((user) => user.is_active));
      } else {
        setUsers([]);
      }
      if (memberResult.status === "fulfilled") {
        setExistingUserIds(
          new Set(
            memberResult.value
              .filter((member) => member.is_active !== false)
              .map((member) => member.user_id)
              .filter((value): value is string => Boolean(value)),
          ),
        );
      }
      setLoading(false);
    });
    return () => {
      cancelled = true;
    };
  }, [isVisible, projectId]);

  const options = useMemo(
    () =>
      users
        .filter((user) => !existingUserIds.has(user.id))
        .map((user) => ({
          label: user.full_name || user.username,
          value: user.id,
          description: user.email,
          avatarUrl: user.avatar_url,
          showAvatar: true,
        })),
    [users, existingUserIds],
  );

  async function handleAdd() {
    setUserError("");
    setFormError("");
    if (!userId) {
      setUserError("Select a person to add.");
      return;
    }
    setSaving(true);
    try {
      await addProjectMember(projectId, { user_id: userId, role });
      setUserId("");
      setRole("member");
      onAdded?.();
      onClose();
    } catch (error) {
      setFormError(errorMessage(error, "Could not add this member. Try again."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <BottomSheet
      isVisible={isVisible}
      onClose={onClose}
      title="Add Members"
      snapPoints={[0.62, 0.82]}
    >
      <View style={styles.form}>
        <Select
          label="Person"
          options={options}
          value={userId}
          onValueChange={(value) => {
            setUserId(value);
            if (userError) setUserError("");
          }}
          placeholder={loading ? "Loading people..." : "Select person"}
          error={userError}
          variant="outline"
          modalTitle="Add member"
          searchable
          searchPlaceholder="Search people..."
          disabled={loading}
        />
        <Picker
          label="Project role"
          options={[
            { value: "member", label: "Member", description: "Can be assigned project tasks." },
            { value: "manager", label: "Manager", description: "Can help manage the project." },
          ]}
          value={role}
          onValueChange={(value) => setRole(value as "member" | "manager")}
          variant="outline"
          modalTitle="Project role"
        />
        {formError ? (
          <Text variant="caption" style={{ fontSize: 14, color: errorColor }}>
            {formError}
          </Text>
        ) : null}
        <Button onPress={() => void handleAdd()} loading={saving} disabled={saving || loading}>
          Add member
        </Button>
      </View>
    </BottomSheet>
  );
}

const styles = StyleSheet.create({
  form: {
    gap: 16,
  },
});
