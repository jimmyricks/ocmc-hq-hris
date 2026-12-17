import { useEffect, useMemo, useRef, useState } from "react";
import {
  Pressable,
  ScrollView,
  StyleSheet,
  useWindowDimensions,
  type NativeScrollEvent,
  type NativeSyntheticEvent,
} from "react-native";
import { Plus } from "lucide-react-native";
import { BottomSheet, useBottomSheet } from "@/components/ui/bottom-sheet";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { ScreenHeader } from "@/components/screen-header";
import { useColor } from "@/hooks/useColor";
import {
  listPlannerActivities,
  listWorkspaceTeams,
  listWorkspaces,
  type PlannerActivity,
  type TeamItem,
  type WorkspaceItem,
} from "@/api/planner";
import { listAllProjects, type Project } from "@/api/projects";
import { AddActivitySheet } from "@/components/planner/add-activity-sheet";
import { ApiError } from "@/api/client";

const WEEKDAYS = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"];
const MAX_LANES = 6;
const BAR_HEIGHT = 16;
const BAR_GAP = 2;
const DAY_NUMBER_HEIGHT = 26;

function startOfDay(date: Date): Date {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate());
}

function addDays(date: Date, n: number): Date {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate() + n);
}

function dayKey(date: Date): string {
  return `${date.getFullYear()}-${date.getMonth()}-${date.getDate()}`;
}

function formatTime(iso: string): string {
  const d = new Date(iso);
  let hours = d.getHours();
  const minutes = d.getMinutes().toString().padStart(2, "0");
  const ampm = hours >= 12 ? "PM" : "AM";
  hours = hours % 12 || 12;
  return `${hours}:${minutes} ${ampm}`;
}

function activityColor(activity: PlannerActivity): string {
  return activity.workspace?.color || "#9ca3af";
}

// Project activities take the project's color; everything else falls back
// to the workspace color. The activities endpoint doesn't embed project
// colors, so they're resolved from the projects list client-side.
function colorForActivity(activity: PlannerActivity, projectColors: Map<string, string>): string {
  if (activity.project?.id) {
    const color = projectColors.get(activity.project.id);
    if (color) return color;
  }
  return activityColor(activity);
}

// Alpha-blend a hex color, e.g. withAlpha("#3b82f6", 0.18) for tinted chips.
function withAlpha(hex: string, alpha: number): string {
  if (!/^#[0-9a-fA-F]{6}$/.test(hex)) return hex;
  const a = Math.round(alpha * 255).toString(16).padStart(2, "0");
  return `${hex}${a}`;
}

interface SpanningActivity {
  activity: PlannerActivity;
  startDay: Date; // inclusive, local date
  endDay: Date; // inclusive, local date
}

function toSpanning(activity: PlannerActivity): SpanningActivity {
  const startDay = startOfDay(new Date(activity.starts_at));
  // ends_at is exclusive for all-day ranges — subtract a millisecond so an
  // event ending exactly at midnight doesn't leak into the next day.
  const endDay = startOfDay(new Date(new Date(activity.ends_at).getTime() - 1));
  return { activity, startDay, endDay: endDay < startDay ? startDay : endDay };
}

// Build the week rows covering a month (Sunday start).
function buildMonthWeeks(year: number, month: number): Date[][] {
  const first = new Date(year, month, 1);
  const start = new Date(year, month, 1 - first.getDay());
  const lastOfMonth = new Date(year, month + 1, 0);
  const weeks: Date[][] = [];
  let cursor = start;
  while (cursor <= lastOfMonth) {
    const week: Date[] = [];
    for (let i = 0; i < 7; i += 1) week.push(addDays(cursor, i));
    weeks.push(week);
    cursor = addDays(cursor, 7);
  }
  return weeks;
}

interface LaneSegment {
  item: SpanningActivity;
  lane: number;
  startCol: number;
  span: number;
  continuesBefore: boolean;
  continuesAfter: boolean;
}

// Assign overlapping activities to lanes for one week row, Timetree-style.
function layoutWeek(week: Date[], items: SpanningActivity[]): { segments: LaneSegment[]; overflowByCol: number[]; lanesUsed: number; hasOverflow: boolean } {
  const weekStart = week[0];
  const weekEnd = week[6];
  const overlapping = items
    .filter((item) => item.startDay <= weekEnd && item.endDay >= weekStart)
    .sort((a, b) => {
      const diff = a.startDay.getTime() - b.startDay.getTime();
      if (diff !== 0) return diff;
      // Longer spans first so they claim the top lanes.
      return (b.endDay.getTime() - b.startDay.getTime()) - (a.endDay.getTime() - a.startDay.getTime());
    });

  const segments: LaneSegment[] = [];
  const laneEnds: number[] = []; // last occupied column per lane
  const overflowByCol = [0, 0, 0, 0, 0, 0, 0];

  for (const item of overlapping) {
    const startCol = Math.max(0, Math.round((item.startDay.getTime() - weekStart.getTime()) / 86400000));
    const endCol = Math.min(6, Math.round((item.endDay.getTime() - weekStart.getTime()) / 86400000));
    let lane = -1;
    for (let l = 0; l < MAX_LANES; l += 1) {
      if ((laneEnds[l] ?? -1) < startCol) {
        lane = l;
        break;
      }
    }
    if (lane === -1) {
      for (let c = startCol; c <= endCol; c += 1) overflowByCol[c] += 1;
      continue;
    }
    laneEnds[lane] = endCol;
    segments.push({
      item,
      lane,
      startCol,
      span: endCol - startCol + 1,
      continuesBefore: item.startDay < weekStart,
      continuesAfter: item.endDay > weekEnd,
    });
  }
  const lanesUsed = segments.reduce((max, seg) => Math.max(max, seg.lane + 1), 0);
  return { segments, overflowByCol, lanesUsed, hasOverflow: overflowByCol.some((c) => c > 0) };
}

function ActivityRow({ activity, projectColors }: { activity: PlannerActivity; projectColors: Map<string, string> }) {
  const mutedColor = useColor("textMuted");
  const borderColor = useColor("border");
  const color = colorForActivity(activity, projectColors);
  const caption = [
    activity.project?.name,
    activity.source_type === "task" && activity.assignee_name ? activity.assignee_name : null,
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <View style={[styles.activityRow, { borderColor }]}>
      <View style={[styles.activityBar, { backgroundColor: color }]} />
      <View style={styles.activityBody}>
        <Text style={styles.activityTitle} numberOfLines={2}>
          {activity.title}
        </Text>
        {caption ? (
          <Text variant="caption" style={{ fontSize: 13 }} numberOfLines={1}>
            {caption}
          </Text>
        ) : null}
      </View>
      <Text variant="caption" style={{ fontSize: 13, color: mutedColor }}>
        {activity.all_day ? "All day" : formatTime(activity.starts_at)}
      </Text>
    </View>
  );
}

interface MonthGridProps {
  year: number;
  month: number;
  spanning: SpanningActivity[];
  projectColors: Map<string, string>;
  selectedKey: string;
  todayKey: string;
  onSelectDay: (key: string) => void;
}

function MonthGrid({ year, month, spanning, projectColors, selectedKey, todayKey, onSelectDay }: MonthGridProps) {
  const [rowHeight, setRowHeight] = useState(0);
  const mutedColor = useColor("textMuted");
  const borderColor = useColor("border");
  const primaryColor = useColor("primary");
  const primaryForeground = useColor("primaryForeground");
  const selectedBg = useColor("muted");
  const redColor = useColor("red");

  const weeks = useMemo(() => buildMonthWeeks(year, month), [year, month]);

  return (
    <View style={styles.weeksColumn}>
      {weeks.map((week) => {
        const { segments, overflowByCol, lanesUsed } = layoutWeek(week, spanning);
        return (
          <View
            key={dayKey(week[0])}
            style={[styles.weekContainer, { borderColor }]}
            onLayout={(e) => {
              const h = e.nativeEvent.layout.height;
              if (h > 0 && Math.abs(h - rowHeight) > 1) setRowHeight(h);
            }}
          >
            {/* Day numbers */}
            <View style={styles.dayNumberRow}>
              {week.map((date, col) => {
                const key = dayKey(date);
                const inMonth = date.getMonth() === month;
                const isToday = key === todayKey;
                const isSelected = key === selectedKey;
                return (
                  <View key={key} style={styles.dayNumberCol}>
                    <View
                      style={[
                        styles.dayNumberWrap,
                        isToday && { backgroundColor: primaryColor },
                        isSelected && !isToday && { backgroundColor: selectedBg },
                      ]}
                    >
                      <Text
                        style={[
                          { fontSize: 12, fontWeight: isToday || isSelected ? "700" : "400" },
                          // Never pass color: undefined — in RN style merging an
                          // undefined key ERASES the theme color, which is why
                          // these labels were invisible in dark mode.
                          isToday
                            ? { color: primaryForeground }
                            : col === 0
                              ? { color: redColor }
                              : !inMonth
                                ? { color: mutedColor }
                                : {},
                        ]}
                      >
                        {date.getDate()}
                      </Text>
                    </View>
                  </View>
                );
              })}
            </View>

            {/* Spanning activity bars — lane height is 1/6 of the cell so six
                always fit, whatever the row height */}
            {segments.map((seg) => {
              const laneHeight = rowHeight > 0 ? (rowHeight - DAY_NUMBER_HEIGHT) / 6 : BAR_HEIGHT + BAR_GAP;
              return (
              <View
                key={`${seg.item.activity.source_type}-${seg.item.activity.source_id}-${seg.item.activity.starts_at}-${seg.lane}`}
                style={{
                  position: "absolute",
                  top: DAY_NUMBER_HEIGHT + seg.lane * laneHeight,
                  left: `${(seg.startCol / 7) * 100}%`,
                  width: `${(seg.span / 7) * 100}%`,
                  height: laneHeight - BAR_GAP,
                  paddingHorizontal: seg.continuesBefore ? 0 : 1,
                }}
              >
                <View
                  style={{
                    flex: 1,
                    backgroundColor: colorForActivity(seg.item.activity, projectColors),
                    borderRadius: 3,
                    borderTopLeftRadius: seg.continuesBefore ? 0 : 3,
                    borderBottomLeftRadius: seg.continuesBefore ? 0 : 3,
                    borderTopRightRadius: seg.continuesAfter ? 0 : 3,
                    borderBottomRightRadius: seg.continuesAfter ? 0 : 3,
                    justifyContent: "center",
                    paddingHorizontal: 4,
                  }}
                >
                  <Text
                    numberOfLines={1}
                    style={{ color: "#fff", fontSize: 10, fontWeight: "600" }}
                  >
                    {seg.item.activity.title}
                  </Text>
                </View>
              </View>
              );
            })}

            {/* Overflow counts */}
            {overflowByCol.map((count, col) =>
              count > 0 ? (
                <Text
                  key={col}
                  style={{
                    position: "absolute",
                    top: DAY_NUMBER_HEIGHT + lanesUsed * (BAR_HEIGHT + BAR_GAP),
                    left: `${(col / 7) * 100}%`,
                    width: `${100 / 7}%`,
                    textAlign: "center",
                    fontSize: 9,
                    fontWeight: "600",
                    color: mutedColor,
                  }}
                >
                  +{count} more
                </Text>
              ) : null,
            )}

            {/* Day selection overlay */}
            <View style={[StyleSheet.absoluteFill, { flexDirection: "row" }]}>
              {week.map((date) => {
                const key = dayKey(date);
                return (
                  <Pressable
                    key={key}
                    style={{ flex: 1 }}
                    onPress={() => onSelectDay(key)}
                    accessibilityLabel={`Select ${date.toDateString()}`}
                  />
                );
              })}
            </View>
          </View>
        );
      })}
    </View>
  );
}

export default function PlannerScreen() {
  const today = startOfDay(new Date());
  const [visibleYear, setVisibleYear] = useState(today.getFullYear());
  const [visibleMonth, setVisibleMonth] = useState(today.getMonth());
  const [selectedKey, setSelectedKey] = useState(dayKey(today));
  const [activities, setActivities] = useState<PlannerActivity[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const daySheet = useBottomSheet();
  const addSheet = useBottomSheet();
  const [workspaces, setWorkspaces] = useState<WorkspaceItem[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [teams, setTeams] = useState<TeamItem[]>([]);
  const [filterWorkspace, setFilterWorkspace] = useState<string | null>(null);
  const [filterProject, setFilterProject] = useState<string | null>(null);
  const [filterTeam, setFilterTeam] = useState<string | null>(null);

  const { width: screenWidth } = useWindowDimensions();
  const pagerRef = useRef<any>(null);
  const recentering = useRef(false);

  const backgroundColor = useColor("background");
  const mutedColor = useColor("textMuted");
  const borderColor = useColor("border");
  const primaryColor = useColor("primary");
  const primaryForeground = useColor("primaryForeground");
  const redColor = useColor("red");

  useEffect(() => {
    listWorkspaces().then(setWorkspaces).catch(() => {});
    listAllProjects().then(setProjects).catch(() => {});
  }, []);

  // Teams load for the selected workspace filter only; clearing the
  // workspace filter also clears teams in the chip handler.
  useEffect(() => {
    if (!filterWorkspace) return;
    let cancelled = false;
    listWorkspaceTeams(filterWorkspace)
      .then((items) => {
        if (!cancelled) setTeams(items);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [filterWorkspace]);

  useEffect(() => {
    let cancelled = false;
    // Cover three months (previous, visible, next) so the pre-rendered
    // pager pages have data before the user swipes to them.
    const start = new Date(visibleYear, visibleMonth - 1, -7);
    const end = new Date(visibleYear, visibleMonth + 2, 8);
    listPlannerActivities(start, end, {
      project_id: filterProject ?? undefined,
      team_id: filterTeam ?? undefined,
      workspace_id: filterWorkspace ?? undefined,
    })
      .then((items) => {
        if (!cancelled) {
          setActivities(items);
          setError(null);
        }
      })
      .catch((e) => {
        if (!cancelled) {
          setError(e instanceof ApiError ? e.message : "Could not load the calendar.");
          setActivities([]);
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [visibleYear, visibleMonth, reloadKey, filterWorkspace, filterProject, filterTeam]);

  const spanning = useMemo(() => activities.map(toSpanning), [activities]);

  const projectColors = useMemo(() => {
    const map = new Map<string, string>();
    for (const project of projects) {
      if (project.id && project.color) map.set(project.id, project.color);
    }
    return map;
  }, [projects]);

  const byDay = useMemo(() => {
    const map = new Map<string, PlannerActivity[]>();
    for (const item of spanning) {
      for (let d = item.startDay; d <= item.endDay; d = addDays(d, 1)) {
        const key = dayKey(d);
        const list = map.get(key) ?? [];
        list.push(item.activity);
        map.set(key, list);
      }
    }
    return map;
  }, [spanning]);

  const selectedActivities = byDay.get(selectedKey) ?? [];

  const monthLabel = new Date(visibleYear, visibleMonth, 1).toLocaleDateString(undefined, {
    month: "short",
    year: "numeric",
  });

  const todayKey = dayKey(today);

  // Three pager pages: previous, current, next month — pre-rendered so a
  // swipe shows the incoming month immediately, Timetree-style.
  const pages = useMemo(() => {
    const prev = new Date(visibleYear, visibleMonth - 1, 1);
    const next = new Date(visibleYear, visibleMonth + 1, 1);
    return [
      { year: prev.getFullYear(), month: prev.getMonth() },
      { year: visibleYear, month: visibleMonth },
      { year: next.getFullYear(), month: next.getMonth() },
    ];
  }, [visibleYear, visibleMonth]);

  // Recenter the pager whenever the visible month changes.
  useEffect(() => {
    recentering.current = true;
    pagerRef.current?.scrollTo({ x: screenWidth, animated: false });
    const id = setTimeout(() => {
      recentering.current = false;
    }, 50);
    return () => clearTimeout(id);
  }, [visibleYear, visibleMonth, screenWidth]);

  function handlePagerEnd(event: NativeSyntheticEvent<NativeScrollEvent>) {
    if (recentering.current) return;
    const x = event.nativeEvent.contentOffset.x;
    if (x < screenWidth / 2) {
      const prev = new Date(visibleYear, visibleMonth - 1, 1);
      setVisibleYear(prev.getFullYear());
      setVisibleMonth(prev.getMonth());
    } else if (x > screenWidth * 1.5) {
      const next = new Date(visibleYear, visibleMonth + 1, 1);
      setVisibleYear(next.getFullYear());
      setVisibleMonth(next.getMonth());
    } else {
      // Landed back on the center page — snap silently.
      pagerRef.current?.scrollTo({ x: screenWidth, animated: false });
    }
  }

  function handleSelectDay(key: string) {
    setSelectedKey(key);
    daySheet.open();
  }

  return (
    <View style={{ flex: 1, backgroundColor }}>
      <ScreenHeader
        title={monthLabel}
        right={
          <Button
            size="sm"
            icon={Plus}
            onPress={addSheet.open}
            accessibilityLabel="Add activity"
            style={styles.headerActionButton}
          />
        }
      />

      {/* Weekday header */}
      <View style={styles.weekRow}>
        {WEEKDAYS.map((day, i) => (
          <Text
            key={day}
            variant="caption"
            style={[styles.weekday, { color: i === 0 ? redColor : mutedColor }]}
          >
            {day}
          </Text>
        ))}
      </View>

      {/* Month pager — pre-rendered prev/current/next pages */}
      <ScrollView
        ref={pagerRef}
        horizontal
        pagingEnabled
        showsHorizontalScrollIndicator={false}
        style={styles.pager}
        contentOffset={{ x: screenWidth, y: 0 }}
        onMomentumScrollEnd={handlePagerEnd}
        scrollEventThrottle={16}
      >
        {pages.map((page) => (
          <View key={`${page.year}-${page.month}`} style={{ width: screenWidth, flex: 1 }}>
            <ScrollView contentContainerStyle={styles.gridContent}>
              <MonthGrid
                year={page.year}
                month={page.month}
                spanning={spanning}
                projectColors={projectColors}
                selectedKey={selectedKey}
                todayKey={todayKey}
                onSelectDay={handleSelectDay}
              />
            </ScrollView>
          </View>
        ))}
      </ScrollView>

      {/* Filter chips: workspaces, projects, teams */}
      {workspaces.length > 0 || projects.length > 0 ? (
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          style={{ flexGrow: 0 }}
          contentContainerStyle={styles.filterRow}
        >
          {workspaces.map((ws) => {
            const active = filterWorkspace === ws.id;
            const color = ws.color || "#9ca3af";
            return (
              <Pressable
                key={`ws-${ws.id}`}
                onPress={() => {
                  setFilterWorkspace(active ? null : ws.id);
                  setFilterTeam(null);
                  setTeams([]);
                }}
                style={[
                  styles.filterChip,
                  {
                    borderColor: color,
                    backgroundColor: active ? color : withAlpha(color, 0.16),
                  },
                ]}
              >
                <View style={[styles.filterDot, { backgroundColor: active ? "#fff" : color }]} />
                <Text variant="caption" style={{ fontSize: 13, fontWeight: "600", color: active ? "#fff" : color }}>
                  {ws.name}
                </Text>
              </Pressable>
            );
          })}
          {projects.slice(0, 20).map((project) => {
            const active = filterProject === project.id;
            const color = project.color || "#9ca3af";
            return (
              <Pressable
                key={`pr-${project.id}`}
                onPress={() => setFilterProject(active ? null : project.id)}
                style={[
                  styles.filterChip,
                  {
                    borderColor: color,
                    backgroundColor: active ? color : withAlpha(color, 0.16),
                  },
                ]}
              >
                <View style={[styles.filterSquare, { backgroundColor: active ? "#fff" : color }]} />
                <Text variant="caption" style={{ fontSize: 13, fontWeight: "600", color: active ? "#fff" : color }} numberOfLines={1}>
                  {project.name}
                </Text>
              </Pressable>
            );
          })}
          {teams.map((team) => {
            const active = filterTeam === team.id;
            return (
              <Pressable
                key={`tm-${team.id}`}
                onPress={() => setFilterTeam(active ? null : team.id)}
                style={[styles.filterChip, { borderColor }, active && { backgroundColor: primaryColor, borderColor: primaryColor }]}
              >
                <Text
                  variant="caption"
                  style={[
                    { fontSize: 13, fontWeight: "600" },
                    active ? { color: primaryForeground } : {},
                  ]}
                  numberOfLines={1}
                >
                  {team.name}
                </Text>
              </Pressable>
            );
          })}
        </ScrollView>
      ) : null}

      <BottomSheet
        isVisible={daySheet.isVisible}
        onClose={daySheet.close}
        title={new Date(
          Number(selectedKey.split("-")[0]),
          Number(selectedKey.split("-")[1]),
          Number(selectedKey.split("-")[2]),
        ).toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })}
        snapPoints={[0.45, 0.75]}
      >
        {loading ? (
          <View style={{ alignItems: "center", paddingVertical: 24 }}>
            <Spinner />
          </View>
        ) : error ? (
          <View style={{ alignItems: "center", paddingVertical: 16, gap: 12 }}>
            <Text variant="caption" style={{ fontSize: 14, textAlign: "center" }}>
              {error}
            </Text>
            <Button onPress={() => { setLoading(true); setReloadKey((k) => k + 1); }}>Try again</Button>
          </View>
        ) : selectedActivities.length === 0 ? (
          <Text variant="caption" style={{ fontSize: 14, textAlign: "center", marginTop: 12 }}>
            Nothing scheduled for this day.
          </Text>
        ) : (
          selectedActivities.map((activity) => (
            <ActivityRow
              key={`${activity.source_type}-${activity.source_id}-${activity.starts_at}`}
              activity={activity}
              projectColors={projectColors}
            />
          ))
        )}
      </BottomSheet>

      <AddActivitySheet
        isVisible={addSheet.isVisible}
        onClose={addSheet.close}
        initialDate={new Date(
          Number(selectedKey.split("-")[0]),
          Number(selectedKey.split("-")[1]),
          Number(selectedKey.split("-")[2]),
        )}
        projects={projects}
        workspaceId={filterWorkspace}
        onCreated={() => setReloadKey((k) => k + 1)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  headerActionButton: {
    width: 34,
    height: 34,
    paddingHorizontal: 0,
  },
  filterRow: {
    gap: 8,
    paddingHorizontal: 16,
    paddingTop: 2,
    paddingBottom: 10,
  },
  filterChip: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    borderWidth: 1,
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  filterDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  filterSquare: {
    width: 8,
    height: 8,
    borderRadius: 2,
  },
  weekRow: {
    flexDirection: "row",
    paddingHorizontal: 8,
    paddingVertical: 6,
  },
  weekday: {
    flex: 1,
    textAlign: "center",
    fontSize: 11,
    fontWeight: "600",
  },
  pager: {
    flex: 1,
  },
  gridContent: {
    flexGrow: 1,
    paddingBottom: 8,
  },
  weeksColumn: {
    flex: 1,
  },
  weekContainer: {
    flex: 1,
    minHeight: DAY_NUMBER_HEIGHT + (BAR_HEIGHT + BAR_GAP) + 8,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderBottomWidth: StyleSheet.hairlineWidth,
    marginHorizontal: 0,
    position: "relative",
    overflow: "hidden",
  },
  dayNumberRow: {
    flexDirection: "row",
    height: DAY_NUMBER_HEIGHT,
    alignItems: "center",
  },
  dayNumberCol: {
    flex: 1,
    alignItems: "center",
  },
  dayNumberWrap: {
    width: 22,
    height: 22,
    borderRadius: 11,
    alignItems: "center",
    justifyContent: "center",
  },
  activityRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingVertical: 10,
    borderBottomWidth: StyleSheet.hairlineWidth,
  },
  activityBar: {
    width: 4,
    alignSelf: "stretch",
    borderRadius: 2,
  },
  activityBody: {
    flex: 1,
    gap: 2,
  },
  activityTitle: {
    fontSize: 15,
    fontWeight: "500",
  },
});
