import { useEffect, useMemo, useState } from "react";
import { Pressable, StyleSheet, Switch } from "react-native";
import {
  Briefcase,
  Check,
  Code,
  Folder,
  Megaphone,
  Palette,
  Rocket,
  type LucideProps,
} from "lucide-react-native";
import { BottomSheet } from "@/components/ui/bottom-sheet";
import { Button } from "@/components/ui/button";
import { DatePicker } from "@/components/ui/date-picker";
import { Icon } from "@/components/ui/icon";
import { Input } from "@/components/ui/input";
import { Picker } from "@/components/ui/picker";
import { Select } from "@/components/ui/select";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";
import { BORDER_RADIUS } from "@/theme/globals";
import { ApiError } from "@/api/client";
import { createProject, updateProject, type Project, type ProjectCreateBody } from "@/api/projects";
import { lookupUsers, type DirectoryUser } from "@/api/users";

type ProjectType = ProjectCreateBody["project_type"];

const PROJECT_TYPE_OPTIONS: {
  value: ProjectType;
  label: string;
  description: string;
}[] = [
  {
    value: "album_ep",
    label: "Album / EP",
    description: "Release work organized around songs and milestones.",
  },
  {
    value: "event",
    label: "Event",
    description: "Deadline-led collateral for a concert, launch, or event.",
  },
  {
    value: "general",
    label: "General",
    description: "Ongoing work for retainers, brands, and routines.",
  },
];

const PROJECT_COLORS = [
  "#45aeee",
  "#e8488a",
  "#ee8134",
  "#3db95c",
  "#4ba8c0",
  "#e93f33",
  "#1a1a1a",
  "#54b8f7",
  "#fb5d9b",
  "#eee455",
];

const PROJECT_ICONS: {
  value: string;
  label: string;
  icon: React.ComponentType<LucideProps>;
}[] = [
  { value: "folder", label: "Folder", icon: Folder },
  { value: "briefcase", label: "Briefcase", icon: Briefcase },
  { value: "rocket", label: "Rocket", icon: Rocket },
  { value: "code", label: "Code", icon: Code },
  { value: "design", label: "Design", icon: Palette },
  { value: "marketing", label: "Marketing", icon: Megaphone },
];

function isoDate(date: Date | undefined): string | null {
  if (!date) return null;
  const month = `${date.getMonth() + 1}`.padStart(2, "0");
  const day = `${date.getDate()}`.padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}

function errorMessage(error: unknown, fallback: string): string {
  return error instanceof ApiError ? error.message : fallback;
}

function parseIsoDate(value: string | null | undefined): Date | undefined {
  if (!value) return undefined;
  const parsed = new Date(value.length === 10 ? `${value}T00:00:00` : value);
  return Number.isNaN(parsed.getTime()) ? undefined : parsed;
}

function initialFormValues(project: Project | null | undefined) {
  return {
    name: project?.name ?? "",
    description: project?.description ?? "",
    projectType: (project?.project_type as ProjectType | undefined) ?? "general",
    managerId: project?.manager_id ?? "",
    startDate: parseIsoDate(project?.start_date),
    endDate: parseIsoDate(project?.end_date),
    isContinuous: Boolean(project?.is_continuous),
    color: project?.color || PROJECT_COLORS[0],
    icon: project?.icon || "folder",
  };
}

function contrastColor(hex: string): string {
  const value = hex.replace("#", "");
  if (!/^[0-9a-f]{6}$/i.test(value)) return "#ffffff";
  const red = parseInt(value.slice(0, 2), 16) / 255;
  const green = parseInt(value.slice(2, 4), 16) / 255;
  const blue = parseInt(value.slice(4, 6), 16) / 255;
  const luminance = 0.2126 * red + 0.7152 * green + 0.0722 * blue;
  return luminance > 0.62 ? "#1a1a1a" : "#ffffff";
}

export function ProjectFormSheet({
  isVisible,
  onClose,
  onCreated,
  onUpdated,
  project = null,
}: {
  isVisible: boolean;
  onClose: () => void;
  onCreated?: (project: Project) => void;
  onUpdated?: (project: Project) => void;
  project?: Project | null;
}) {
  const initialValues = initialFormValues(project);
  const editing = Boolean(project?.id);
  const [name, setName] = useState(initialValues.name);
  const [description, setDescription] = useState(initialValues.description);
  const [projectType, setProjectType] = useState<ProjectType>(initialValues.projectType);
  const [managerId, setManagerId] = useState(initialValues.managerId);
  const [users, setUsers] = useState<DirectoryUser[]>([]);
  const [loadingUsers, setLoadingUsers] = useState(true);
  const [startDate, setStartDate] = useState<Date | undefined>(initialValues.startDate);
  const [endDate, setEndDate] = useState<Date | undefined>(initialValues.endDate);
  const [isContinuous, setIsContinuous] = useState(initialValues.isContinuous);
  const [color, setColor] = useState(initialValues.color);
  const [icon, setIcon] = useState(initialValues.icon);
  const [nameError, setNameError] = useState("");
  const [managerError, setManagerError] = useState("");
  const [dateError, setDateError] = useState("");
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  const primaryColor = useColor("primary");
  const mutedColor = useColor("textMuted");
  const errorColor = useColor("error");
  const borderColor = useColor("border");
  const secondaryColor = useColor("secondary");
  const secondaryForeground = useColor("secondaryForeground");

  useEffect(() => {
    if (!isVisible || users.length > 0) return;
    let cancelled = false;
    lookupUsers({ pageSize: 100 })
      .then((rows) => {
        if (!cancelled) setUsers(rows.filter((user) => user.is_active));
      })
      .catch(() => {
        if (!cancelled) setUsers([]);
      })
      .finally(() => {
        if (!cancelled) setLoadingUsers(false);
      });
    return () => {
      cancelled = true;
    };
  }, [isVisible, users.length]);

  function resetForm() {
    const values = initialFormValues(project);
    setName(values.name);
    setDescription(values.description);
    setProjectType(values.projectType);
    setManagerId(values.managerId);
    setStartDate(values.startDate);
    setEndDate(values.endDate);
    setIsContinuous(values.isContinuous);
    setColor(values.color);
    setIcon(values.icon);
    setNameError("");
    setManagerError("");
    setDateError("");
    setFormError("");
  }

  const managerOptions = useMemo(
    () =>
      users.map((user) => ({
        label: user.full_name || user.username,
        value: user.id,
        description: user.email,
        avatarUrl: user.avatar_url,
        showAvatar: true,
      })),
    [users],
  );

  function validate(): boolean {
    let valid = true;
    const startIso = isoDate(startDate);
    const endIso = isoDate(endDate);
    setNameError("");
    setManagerError("");
    setDateError("");
    setFormError("");

    if (!name.trim()) {
      setNameError("Enter a project name.");
      valid = false;
    }
    if (!managerId) {
      setManagerError("Select a project manager.");
      valid = false;
    }
    if (!isContinuous && startIso && endIso && endIso < startIso) {
      setDateError("End date must be the same as or after the start date.");
      valid = false;
    }
    return valid;
  }

  async function handleSave() {
    if (saving || !validate()) return;
    setSaving(true);
    const body = {
      name: name.trim(),
      description: description.trim() || null,
      project_type: projectType,
      color,
      icon,
      manager_id: managerId,
      start_date: isoDate(startDate),
      end_date: isContinuous ? null : isoDate(endDate),
      is_continuous: isContinuous,
    };
    try {
      if (editing && project?.id) {
        const updated = await updateProject(project.id, body);
        onUpdated?.(updated);
      } else {
        const created = await createProject({
          ...body,
          status: "active",
        });
        onCreated?.(created);
      }
      resetForm();
      onClose();
    } catch (error) {
      setFormError(
        errorMessage(
          error,
          editing ? "Could not update the project. Try again." : "Could not create the project. Try again.",
        ),
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <BottomSheet
      isVisible={isVisible}
      onClose={onClose}
      title={editing ? "Configure Project" : "New Project"}
      snapPoints={[0.82, 0.95]}
    >
      <View style={styles.form}>
        <Input
          label="Project name"
          placeholder="Project name"
          value={name}
          onChangeText={(value) => {
            setName(value);
            if (nameError) setNameError("");
          }}
          error={nameError}
          maxLength={255}
          variant="outline"
          labelPosition="stacked"
        />

        <Select
          label="Project manager"
          options={managerOptions}
          value={managerId}
          onValueChange={(value) => {
            setManagerId(value);
            if (managerError) setManagerError("");
          }}
          placeholder={loadingUsers ? "Loading people..." : "Select manager"}
          error={managerError}
          variant="outline"
          modalTitle="Project manager"
          searchable
          searchPlaceholder="Search people..."
          disabled={loadingUsers}
        />

        <Picker
          label="Project type"
          options={PROJECT_TYPE_OPTIONS}
          value={projectType}
          onValueChange={(value) => setProjectType(value as ProjectType)}
          variant="outline"
          modalTitle="Project type"
        />

        <Input
          label="Description"
          placeholder="Add project details..."
          value={description}
          onChangeText={setDescription}
          type="textarea"
          rows={3}
          variant="outline"
        />

        <View style={styles.switchRow}>
          <View style={styles.switchCopy}>
            <Text style={styles.switchLabel}>Continuous project</Text>
            <Text variant="caption" style={{ fontSize: 14, color: mutedColor }}>
              No fixed end date
            </Text>
          </View>
          <Switch
            value={isContinuous}
            onValueChange={(value) => {
              setIsContinuous(value);
              if (value) setEndDate(undefined);
              if (dateError) setDateError("");
            }}
          />
        </View>

        <View style={styles.formColumns}>
          <View style={styles.formColumn}>
            <DatePicker
              label="Start date"
              mode="date"
              value={startDate}
              onChange={(value) => {
                setStartDate(value);
                if (dateError) setDateError("");
              }}
              variant="outline"
              placeholder="Select date"
            />
          </View>
          <View style={styles.formColumn}>
            <DatePicker
              label="End date"
              mode="date"
              value={endDate}
              onChange={(value) => {
                setEndDate(value);
                if (dateError) setDateError("");
              }}
              variant="outline"
              placeholder={isContinuous ? "No end date" : "Select date"}
              disabled={isContinuous}
              error={dateError}
            />
          </View>
        </View>

        <View style={styles.appearanceSection}>
          <Text style={styles.sectionLabel}>Color</Text>
          <View style={styles.colorRow}>
            {PROJECT_COLORS.map((choice) => {
              const selected = color === choice;
              return (
                <Pressable
                  key={choice}
                  accessibilityRole="button"
                  accessibilityLabel={`Select color ${choice}`}
                  accessibilityState={{ selected }}
                  onPress={() => setColor(choice)}
                  style={[
                    styles.colorChoice,
                    { backgroundColor: choice },
                    selected && { borderColor: primaryColor },
                  ]}
                >
                  {selected ? (
                    <Icon name={Check} size={18} color={contrastColor(choice)} />
                  ) : null}
                </Pressable>
              );
            })}
          </View>
        </View>

        <View style={styles.appearanceSection}>
          <Text style={styles.sectionLabel}>Icon</Text>
          <View style={styles.iconGrid}>
            {PROJECT_ICONS.map((option) => {
              const selected = icon === option.value;
              return (
                <Pressable
                  key={option.value}
                  accessibilityRole="button"
                  accessibilityState={{ selected }}
                  onPress={() => setIcon(option.value)}
                  style={[
                    styles.iconChoice,
                    {
                      borderColor: selected ? primaryColor : borderColor,
                      backgroundColor: selected ? secondaryColor : "transparent",
                    },
                  ]}
                >
                  <Icon
                    name={option.icon}
                    size={20}
                    color={selected ? primaryColor : secondaryForeground}
                  />
                  <Text
                    variant="caption"
                    style={{
                      fontSize: 13,
                      fontWeight: selected ? "600" : "500",
                      color: selected ? primaryColor : secondaryForeground,
                    }}
                  >
                    {option.label}
                  </Text>
                </Pressable>
              );
            })}
          </View>
        </View>

        {formError ? (
          <Text variant="caption" style={{ fontSize: 14, color: errorColor }}>
            {formError}
          </Text>
        ) : null}

        <Button onPress={() => void handleSave()} loading={saving} disabled={saving}>
          {editing ? "Save changes" : "Create project"}
        </Button>
      </View>
    </BottomSheet>
  );
}

const styles = StyleSheet.create({
  form: {
    gap: 16,
  },
  switchRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 16,
  },
  switchCopy: {
    flex: 1,
    gap: 2,
  },
  switchLabel: {
    fontSize: 15,
    fontWeight: "600",
  },
  formColumns: {
    flexDirection: "row",
    gap: 12,
  },
  formColumn: {
    flex: 1,
    minWidth: 0,
  },
  appearanceSection: {
    gap: 8,
  },
  sectionLabel: {
    fontSize: 14,
    fontWeight: "600",
  },
  colorRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 10,
  },
  colorChoice: {
    width: 40,
    height: 40,
    borderRadius: 20,
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 3,
    borderColor: "transparent",
  },
  iconGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
  },
  iconChoice: {
    width: "31.5%",
    minHeight: 66,
    borderWidth: 1,
    borderRadius: BORDER_RADIUS,
    alignItems: "center",
    justifyContent: "center",
    gap: 5,
    paddingHorizontal: 6,
    paddingVertical: 8,
  },
});
