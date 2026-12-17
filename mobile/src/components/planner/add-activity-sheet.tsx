import { useState } from "react";
import { StyleSheet, Switch } from "react-native";
import { BottomSheet } from "@/components/ui/bottom-sheet";
import { Button } from "@/components/ui/button";
import { DatePicker } from "@/components/ui/date-picker";
import { Input } from "@/components/ui/input";
import { Picker } from "@/components/ui/picker";
import { Select } from "@/components/ui/select";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";
import { createPlannerEvent } from "@/api/planner";
import type { Project } from "@/api/projects";
import { ApiError } from "@/api/client";

type EventType = "plan" | "milestone" | "event" | "lesson" | "recording" | "holiday" | "non_working";

const EVENT_TYPE_OPTIONS: { label: string; value: EventType }[] = [
  { label: "Event", value: "event" },
  { label: "Plan", value: "plan" },
  { label: "Milestone", value: "milestone" },
  { label: "Lesson", value: "lesson" },
  { label: "Recording", value: "recording" },
  { label: "Holiday", value: "holiday" },
  { label: "Non-working", value: "non_working" },
];

function roundUpHour(date: Date): Date {
  const d = new Date(date);
  d.setMinutes(0, 0, 0);
  d.setHours(d.getHours() + 1);
  return d;
}

export function AddActivitySheet({
  isVisible,
  onClose,
  initialDate,
  projects,
  workspaceId,
  onCreated,
}: {
  isVisible: boolean;
  onClose: () => void;
  initialDate: Date;
  projects: Project[];
  workspaceId?: string | null;
  onCreated: () => void;
}) {
  const errorColor = useColor("error");

  const [title, setTitle] = useState("");
  const [eventType, setEventType] = useState<EventType>("event");
  const [projectId, setProjectId] = useState<string | null>(null);
  const [allDay, setAllDay] = useState(false);
  const [date, setDate] = useState(initialDate);
  const [startTime, setStartTime] = useState(() => roundUpHour(new Date()));
  const [endTime, setEndTime] = useState(() => roundUpHour(new Date()));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Reset the form each time the sheet opens, seeded with the selected day.
  const [seedKey, setSeedKey] = useState<string | null>(null);
  const openKey = isVisible ? initialDate.toDateString() : null;
  if (openKey && seedKey !== openKey) {
    setSeedKey(openKey);
    setTitle("");
    setEventType("event");
    setProjectId(null);
    setAllDay(false);
    setDate(initialDate);
    const start = roundUpHour(new Date());
    setStartTime(start);
    setEndTime(roundUpHour(start));
    setError(null);
  }

  function combine(d: Date, t: Date): Date {
    return new Date(d.getFullYear(), d.getMonth(), d.getDate(), t.getHours(), t.getMinutes());
  }

  async function handleCreate() {
    if (!title.trim()) {
      setError("Title is required.");
      return;
    }
    let startsAt: Date;
    let endsAt: Date;
    if (allDay) {
      startsAt = new Date(date.getFullYear(), date.getMonth(), date.getDate(), 0, 0);
      endsAt = new Date(date.getFullYear(), date.getMonth(), date.getDate() + 1, 0, 0);
    } else {
      startsAt = combine(date, startTime);
      endsAt = combine(date, endTime);
      if (endsAt <= startsAt) {
        setError("End time must be after the start time.");
        return;
      }
    }
    setSaving(true);
    setError(null);
    try {
      await createPlannerEvent({
        title: title.trim(),
        event_type: eventType,
        project_id: projectId,
        workspace_id: workspaceId ?? null,
        starts_at: startsAt.toISOString(),
        ends_at: endsAt.toISOString(),
        all_day: allDay,
        artist_portal_visible: false,
      });
      onCreated();
      onClose();
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not create the activity.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <BottomSheet isVisible={isVisible} onClose={onClose} title="Add Activity" snapPoints={[0.75, 0.95]}>
      <View style={styles.form}>
        <Input
          label="Title"
          placeholder="What's happening?"
          value={title}
          onChangeText={setTitle}
          variant="outline"
          labelPosition="stacked"
        />

        <Picker
          label="Type"
          options={EVENT_TYPE_OPTIONS}
          value={eventType}
          onValueChange={(v) => setEventType(v as EventType)}
          variant="outline"
          modalTitle="Activity type"
        />

        {projects.length > 0 ? (
          <Select
            label="Project (optional)"
            options={projects.map((p) => ({
              label: p.name ?? "Untitled project",
              value: p.id,
            }))}
            value={projectId ?? undefined}
            onValueChange={(v) => setProjectId(v === projectId ? null : v)}
            placeholder="None"
            variant="outline"
            modalTitle="Link to project"
            searchable
            searchPlaceholder="Search projects..."
          />
        ) : null}

        <View style={styles.switchRow}>
          <Text style={{ fontSize: 15, fontWeight: "500" }}>All day</Text>
          <Switch value={allDay} onValueChange={setAllDay} />
        </View>

        <DatePicker
          label="Date"
          mode="date"
          value={date}
          variant="outline"
          onChange={(d) => d && setDate(d)}
        />

        {!allDay ? (
          <View style={styles.timeRow}>
            <View style={{ flex: 1 }}>
              <DatePicker
                label="Starts"
                mode="time"
                timeFormat="12"
                value={startTime}
                variant="outline"
                onChange={(d) => d && setStartTime(d)}
              />
            </View>
            <View style={{ flex: 1 }}>
              <DatePicker
                label="Ends"
                mode="time"
                timeFormat="12"
                value={endTime}
                variant="outline"
                onChange={(d) => d && setEndTime(d)}
              />
            </View>
          </View>
        ) : null}

        {error ? (
          <Text variant="caption" style={{ fontSize: 14, color: errorColor }}>{error}</Text>
        ) : null}

        <Button onPress={() => void handleCreate()} loading={saving} disabled={saving}>
          Create activity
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
    paddingVertical: 2,
  },
  timeRow: {
    flexDirection: "row",
    gap: 12,
  },
});
