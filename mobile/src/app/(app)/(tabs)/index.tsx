import { useCallback, useEffect, useMemo, useState } from "react";
import { Pressable, RefreshControl, ScrollView, StyleSheet } from "react-native";
import { Link, useRouter } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import * as SecureStore from "expo-secure-store";
import {
  Bell,
  CalendarClock,
  ChevronRight,
  ClipboardList,
  Clock,
  Flame,
  FolderKanban,
  FolderOpen,
  TriangleAlert,
} from "lucide-react-native";
import { GradientBlobs } from "@/components/gradient-blobs";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { MetaBadge } from "@/components/meta-badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";
import { useBottomTabOverflow } from "@/hooks/useBottomTabOverflow";
import { getProfile, type Profile } from "@/api/profile";
import { listAllProjects, type Project } from "@/api/projects";
import { listAllTasks, type Task } from "@/api/tasks";
import {
  getAttendanceToday,
  timeIn,
  timeOut,
  type AttendanceRecord,
} from "@/api/attendance";
import {
  formatDate,
  isOverdue,
  taskStateMeta,
  taskStateOf,
} from "@/lib/display";

// Simple view-based bar chart: one bar per bucket, height normalized to max.
function MiniBars({
  values,
  color,
  height = 56,
  barWidth = 10,
}: {
  values: number[];
  color: string;
  height?: number;
  barWidth?: number;
}) {
  const max = Math.max(...values, 1);
  return (
    <View style={[barStyles.row, { height }]}>
      {values.map((v, i) => (
        <View
          key={i}
          style={[
            barStyles.bar,
            {
              width: barWidth,
              height: Math.max(4, (v / max) * height),
              backgroundColor: color,
              opacity: v === 0 ? 0.25 : 0.55 + (0.45 * v) / max,
            },
          ]}
        />
      ))}
    </View>
  );
}

const barStyles = StyleSheet.create({
  row: {
    flexDirection: "row",
    alignItems: "flex-end",
    gap: 4,
  },
  bar: {
    borderRadius: 3,
  },
});

function startOfDay(d: Date): Date {
  return new Date(d.getFullYear(), d.getMonth(), d.getDate());
}

function taskDueDay(task: Task): Date | null {
  if (!task.due_date) return null;
  const d = new Date(task.due_date.length === 10 ? `${task.due_date}T00:00:00` : task.due_date);
  return Number.isNaN(d.getTime()) ? null : startOfDay(d);
}

function isDone(task: Task): boolean {
  const s = taskStateOf(task);
  return s === "approved" || s === "closed";
}

function formatTime(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  return d.toLocaleTimeString(undefined, { hour: "numeric", minute: "2-digit" });
}

function formatElapsed(ms: number): string {
  const totalSeconds = Math.max(0, Math.floor(ms / 1000));
  const h = Math.floor(totalSeconds / 3600);
  const m = Math.floor((totalSeconds % 3600) / 60);
  const sec = totalSeconds % 60;
  const mm = String(m).padStart(2, "0");
  const ss = String(sec).padStart(2, "0");
  return h > 0 ? `${h}:${mm}:${ss}` : `${mm}:${ss}`;
}

// DTR card: shows today's attendance state with a live ticking timer while
// timed in, plus the time-in/time-out punch action.
function DtrCard() {
  const primaryColor = useColor("primary");
  const [records, setRecords] = useState<AttendanceRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [punching, setPunching] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [nowMs, setNowMs] = useState(() => Date.now());

  const openRecord = records.find((r) => r.status === "open") ?? null;

  const refresh = useCallback(async () => {
    try {
      const today = await getAttendanceToday();
      setRecords(today.records);
      setError(null);
    } catch {
      setError("Could not load attendance.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let ignore = false;
    (async () => {
      try {
        const today = await getAttendanceToday();
        if (ignore) return;
        setRecords(today.records);
        setError(null);
      } catch {
        if (!ignore) setError("Could not load attendance.");
      } finally {
        if (!ignore) setLoading(false);
      }
    })();
    return () => {
      ignore = true;
    };
  }, []);

  // Tick once a second while a record is open so the elapsed timer advances.
  useEffect(() => {
    if (!openRecord) return;
    const id = setInterval(() => setNowMs(Date.now()), 1000);
    return () => clearInterval(id);
  }, [openRecord]);

  async function handlePunch() {
    setPunching(true);
    try {
      if (openRecord) {
        await timeOut();
      } else {
        await timeIn();
      }
      await refresh();
    } catch {
      setError(openRecord ? "Time-out failed." : "Time-in failed.");
    } finally {
      setPunching(false);
    }
  }

  const elapsedMs = openRecord
    ? nowMs - new Date(openRecord.started_at).getTime()
    : 0;
  const finishedHours = records
    .filter((r) => r.status !== "open" && r.hours != null)
    .reduce((sum, r) => sum + (r.hours ?? 0), 0);

  return (
    <Card style={styles.dtrCard}>
      <View style={styles.dtrRow}>
        <View style={[styles.dtrIcon, { backgroundColor: `${primaryColor}1f` }]}>
          <Clock size={18} color={primaryColor} />
        </View>
        <View style={styles.dtrMain}>
          {loading ? (
            <Text variant="caption" style={{ fontSize: 13 }}>Loading attendance...</Text>
          ) : openRecord ? (
            <>
              <Text style={styles.dtrTimer}>{formatElapsed(elapsedMs)}</Text>
              <Text variant="caption" style={{ fontSize: 13 }}>
                Timed in at {formatTime(openRecord.started_at)}
              </Text>
            </>
          ) : (
            <>
              <Text style={styles.dtrStatus}>
                {records.length > 0 ? "Done for today" : "Not timed in"}
              </Text>
              <Text variant="caption" style={{ fontSize: 13 }}>
                {finishedHours > 0
                  ? `${finishedHours.toFixed(2)}h logged today`
                  : "Tap time in to start your day"}
              </Text>
            </>
          )}
          {error ? (
            <Text variant="caption" style={{ fontSize: 12, color: "#ef4444" }}>{error}</Text>
          ) : null}
        </View>
        {!loading && (
          <Button
            size="sm"
            variant={openRecord ? "destructive" : "default"}
            disabled={punching}
            onPress={() => void handlePunch()}
          >
            {punching ? "..." : openRecord ? "Time Out" : "Time In"}
          </Button>
        )}
      </View>
    </Card>
  );
}

export default function HomeScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const tabOverflow = useBottomTabOverflow();
  const backgroundColor = useColor("background");
  const primaryColor = useColor("primary");
  const mutedColor = useColor("textMuted");
  const secondaryColor = useColor("secondary");

  const [profile, setProfile] = useState<Profile | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [lastAccessed, setLastAccessed] = useState<{ id: string; name: string } | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    const [p, pr, t, last] = await Promise.all([
      getProfile().catch(() => null),
      listAllProjects(),
      listAllTasks(),
      SecureStore.getItemAsync("last_accessed_project").catch(() => null),
    ]);
    setProfile(p);
    setProjects(pr);
    setTasks(t);
    if (last) {
      try {
        setLastAccessed(JSON.parse(last));
      } catch {
        setLastAccessed(null);
      }
    }
    setError(null);
  }, []);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      getProfile().catch(() => null),
      listAllProjects(),
      listAllTasks(),
      SecureStore.getItemAsync("last_accessed_project").catch(() => null),
    ])
      .then(([p, pr, t, last]) => {
        if (cancelled) return;
        setProfile(p);
        setProjects(pr);
        setTasks(t);
        if (last) {
          try {
            setLastAccessed(JSON.parse(last));
          } catch {
            setLastAccessed(null);
          }
        }
      })
      .catch(() => {
        if (!cancelled) setError("Could not load your dashboard.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleRefresh() {
    setRefreshing(true);
    try {
      await load();
    } catch {
      setError("Could not load your dashboard.");
    } finally {
      setRefreshing(false);
    }
  }

  const stats = useMemo(() => {
    const open = tasks.filter((t) => !isDone(t) && taskStateOf(t) !== "cancelled");
    const done = tasks.filter(isDone);
    const overdue = open.filter(isOverdue);
    const urgent = open.filter((t) => t.priority === "urgent");
    const completion = tasks.length ? Math.round((done.length / tasks.length) * 100) : 0;

    const today = startOfDay(new Date());
    const weekEnd = new Date(today.getTime() + 7 * 24 * 60 * 60 * 1000);
    const dueSoon = open.filter((t) => {
      const due = taskDueDay(t);
      return due !== null && due.getTime() <= weekEnd.getTime();
    });

    const weekMs = 7 * 24 * 60 * 60 * 1000;
    const weekly = new Array(8).fill(0) as number[];
    for (const t of open) {
      const due = taskDueDay(t);
      if (!due) continue;
      const idx = Math.floor((due.getTime() - today.getTime()) / weekMs);
      const clamped = Math.min(Math.max(idx, 0), weekly.length - 1);
      weekly[clamped] += 1;
    }

    const todays = open
      .filter((t) => {
        const due = taskDueDay(t);
        return due !== null && due.getTime() <= today.getTime();
      })
      .sort((a, b) => {
        const da = taskDueDay(a)?.getTime() ?? 0;
        const db = taskDueDay(b)?.getTime() ?? 0;
        return da - db;
      })
      .slice(0, 6);

    const activeProjects = projects.filter(
      (p) => (p.status ?? "active").toLowerCase() === "active",
    );

    return { open, done, overdue, urgent, dueSoon, completion, weekly, todays, activeProjects };
  }, [tasks, projects]);

  const firstName =
    profile?.nickname ??
    profile?.first_name ??
    profile?.full_name?.split(/\s+/)[0] ??
    "there";
  const onTrack = stats.overdue.length === 0;

  if (loading) {
    return (
      <View style={[styles.screen, { backgroundColor, paddingTop: insets.top + 12 }]}>
        <GradientBlobs />
        <View style={styles.skeletonWrap}>
          <Skeleton height={34} style={styles.skeletonTitle} />
          <Skeleton height={190} style={styles.skeletonCard} />
          <View style={styles.skeletonRow}>
            <Skeleton height={140} style={styles.skeletonHalf} />
            <Skeleton height={140} style={styles.skeletonHalf} />
          </View>
          <Skeleton height={220} style={styles.skeletonCard} />
        </View>
      </View>
    );
  }

  return (
    <View style={[styles.screen, { backgroundColor }]}>
      <GradientBlobs />
      <ScrollView
        contentContainerStyle={{
          paddingTop: insets.top + 8,
          paddingHorizontal: 16,
          paddingBottom: 32 + tabOverflow,
        }}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={handleRefresh} />
        }
      >
        {/* Top bar: brand left, notifications far right */}
        <View style={styles.topBar}>
          <Text style={styles.brand}>OCHQ</Text>
          <Pressable
            accessibilityLabel="Notifications"
            hitSlop={8}
            style={styles.bellButton}
            onPress={() => router.push("/settings/notifications")}
          >
            <Bell size={20} color={mutedColor} />
          </Pressable>
        </View>

        {/* Greeting */}
        <View style={styles.greetingText}>
          <Text style={styles.greetingTitle}>Hey {firstName}, 👋</Text>
          <Text style={styles.greetingSub}>
            Here&apos;s your <Text style={[styles.greetingSub, { color: primaryColor }]}>project update.</Text>
          </Text>
        </View>

        {error ? (
          <Text variant="caption" style={{ color: mutedColor, marginBottom: 12 }}>
            {error} Pull down to retry.
          </Text>
        ) : null}

        {/* DTR time-in card */}
        <DtrCard />

        {/* Project Snapshot card */}
        <Card style={styles.snapshotCard}>
          <Text style={styles.cardLabel}>Project Snapshot</Text>
          <View style={styles.snapshotBody}>
            <View style={styles.snapshotLeft}>
              <Text style={styles.bigPercent}>{stats.completion}%</Text>
              <Text variant="caption" style={{ fontSize: 13 }}>
                Project completion
              </Text>
              <View style={styles.trackBadge}>
                <View
                  style={[
                    styles.trackDot,
                    { backgroundColor: onTrack ? "#22c55e" : "#ef4444" },
                  ]}
                />
                <Text style={[styles.trackText, { color: onTrack ? "#16a34a" : "#dc2626" }]}>
                  {onTrack ? "On Track" : "At Risk"}
                </Text>
              </View>
            </View>
            <View style={styles.snapshotChart}>
              <MiniBars values={stats.weekly} color={primaryColor} height={90} barWidth={13} />
              <Text variant="caption" style={{ fontSize: 11, marginTop: 8 }}>
                Open tasks by week
              </Text>
            </View>
          </View>
        </Card>

        {/* Quick links */}
        <View style={styles.quickRow}>
          <Pressable style={styles.quickItem} onPress={() => router.push("/project/all")}>
            <Card style={styles.quickCard}>
              <View style={[styles.quickIcon, { backgroundColor: "#ef44441f" }]}>
                <Flame size={16} color="#ef4444" />
              </View>
              <Text style={styles.quickValue}>{stats.urgent.length}</Text>
              <Text variant="caption" style={{ fontSize: 12 }} numberOfLines={1}>
                Urgent tasks
              </Text>
            </Card>
          </Pressable>
          <Pressable style={styles.quickItem} onPress={() => router.push("/planner")}>
            <Card style={styles.quickCard}>
              <View style={[styles.quickIcon, { backgroundColor: "#f59e0b1f" }]}>
                <CalendarClock size={16} color="#f59e0b" />
              </View>
              <Text style={styles.quickValue}>{stats.dueSoon.length}</Text>
              <Text variant="caption" style={{ fontSize: 12 }} numberOfLines={1}>
                Deadlines
              </Text>
            </Card>
          </Pressable>
          <Pressable
            style={styles.quickItem}
            onPress={() =>
              router.push(lastAccessed ? `/project/${lastAccessed.id}` : "/projects")
            }
          >
            <Card style={styles.quickCard}>
              <View style={[styles.quickIcon, { backgroundColor: `${primaryColor}1f` }]}>
                <FolderOpen size={16} color={primaryColor} />
              </View>
              <Text style={styles.quickValueSmall} numberOfLines={1}>
                {lastAccessed ? lastAccessed.name : "—"}
              </Text>
              <Text variant="caption" style={{ fontSize: 12 }} numberOfLines={1}>
                Last accessed
              </Text>
            </Card>
          </Pressable>
        </View>

        {/* Stat cards row */}
        <View style={styles.statRow}>
          <Card style={styles.statCard}>
            <View style={[styles.statIconChip, { backgroundColor: `${primaryColor}1f` }]}>
              <FolderKanban size={16} color={primaryColor} />
            </View>
            <Text variant="caption" style={{ fontSize: 13 }}>
              Active Projects
            </Text>
            <Text style={styles.statValue}>{stats.activeProjects.length}</Text>
            <Text variant="caption" style={{ fontSize: 12 }}>
              {projects.length} total
            </Text>
          </Card>
          <Card style={styles.statCard}>
            <View style={[styles.statIconChip, { backgroundColor: "#ef44441f" }]}>
              <TriangleAlert size={16} color="#ef4444" />
            </View>
            <Text variant="caption" style={{ fontSize: 13 }}>
              Overdue Tasks
            </Text>
            <Text style={styles.statValue}>{stats.overdue.length}</Text>
            <Text variant="caption" style={{ fontSize: 12 }}>
              of {stats.open.length} open
            </Text>
          </Card>
        </View>

        {/* Today's tasks */}
        <View style={styles.sectionHeader}>
          <Text style={styles.sectionTitle}>Today&apos;s Tasks</Text>
          <Link href="/project/all" asChild>
            <Pressable>
              <Text style={[styles.viewAll, { color: mutedColor }]}>View All</Text>
            </Pressable>
          </Link>
        </View>

        {stats.todays.length === 0 ? (
          <Card style={styles.emptyCard}>
            <Text variant="caption" style={{ fontSize: 14 }}>
              Nothing due today. Enjoy the breather.
            </Text>
          </Card>
        ) : (
          stats.todays.map((task) => {
            const meta = taskStateMeta(task);
            const overdue = isOverdue(task);
            return (
              <Pressable
                key={task.id}
                onPress={() =>
                  router.push(`/project/${task.project_id ?? "all"}`)
                }
              >
                <Card style={styles.todayRow}>
                  <View style={[styles.todayIcon, { backgroundColor: secondaryColor }]}>
                    <ClipboardList size={16} color={mutedColor} />
                  </View>
                  <View style={styles.todayMain}>
                    <Text style={styles.todayTitle} numberOfLines={1}>
                      {task.title ?? "Untitled task"}
                    </Text>
                    <Text variant="caption" style={{ fontSize: 12 }} numberOfLines={1}>
                      {[task.project_name, overdue ? `Overdue · ${formatDate(task.due_date)}` : formatDate(task.due_date)]
                        .filter(Boolean)
                        .join(" · ")}
                    </Text>
                  </View>
                  <MetaBadge bg={meta.bg} fg={meta.fg}>{meta.label}</MetaBadge>
                  <ChevronRight size={16} color={mutedColor} />
                </Card>
              </Pressable>
            );
          })
        )}

      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1 },
  skeletonWrap: { paddingHorizontal: 16, gap: 14 },
  skeletonTitle: { width: "60%", borderRadius: 10 },
  skeletonCard: { borderRadius: 20 },
  skeletonRow: { flexDirection: "row", gap: 12 },
  skeletonHalf: { flex: 1, borderRadius: 20 },
  topBar: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginBottom: 14,
  },
  brand: { fontSize: 20, fontWeight: "800", letterSpacing: 1.5 },
  bellButton: { padding: 6 },
  greetingText: { gap: 2, marginBottom: 18 },
  greetingTitle: { fontSize: 24, fontWeight: "700" },
  greetingSub: { fontSize: 20, fontWeight: "600", color: "#9ca3af" },
  dtrCard: { padding: 16, borderRadius: 20, marginBottom: 12 },
  dtrRow: { flexDirection: "row", alignItems: "center", gap: 12 },
  dtrIcon: {
    width: 40,
    height: 40,
    borderRadius: 12,
    alignItems: "center",
    justifyContent: "center",
  },
  dtrMain: { flex: 1, gap: 1 },
  dtrTimer: { fontSize: 24, fontWeight: "800", letterSpacing: -0.5, fontVariant: ["tabular-nums"] },
  dtrStatus: { fontSize: 17, fontWeight: "700" },
  snapshotCard: { padding: 20, borderRadius: 20, marginBottom: 12, minHeight: 190 },
  cardLabel: { fontSize: 15, fontWeight: "700", marginBottom: 12 },
  snapshotBody: { flexDirection: "row", alignItems: "flex-end", gap: 12, flex: 1 },
  snapshotLeft: { gap: 4 },
  bigPercent: { fontSize: 52, fontWeight: "800", letterSpacing: -1.5 },
  trackBadge: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    marginTop: 8,
  },
  trackDot: { width: 7, height: 7, borderRadius: 4 },
  trackText: { fontSize: 13, fontWeight: "600" },
  snapshotChart: { flex: 1, alignItems: "flex-end", justifyContent: "flex-end" },
  quickRow: { flexDirection: "row", gap: 10, marginBottom: 12 },
  quickItem: { flex: 1 },
  quickCard: { padding: 12, borderRadius: 18, gap: 3, minHeight: 108 },
  quickIcon: {
    width: 30,
    height: 30,
    borderRadius: 9,
    alignItems: "center",
    justifyContent: "center",
    marginBottom: 6,
  },
  quickValue: { fontSize: 22, fontWeight: "800", letterSpacing: -0.5 },
  quickValueSmall: { fontSize: 14, fontWeight: "700", lineHeight: 20 },
  statRow: { flexDirection: "row", gap: 12, marginBottom: 20 },
  statCard: { flex: 1, padding: 16, borderRadius: 20, gap: 4, minHeight: 148 },
  statIconChip: {
    width: 32,
    height: 32,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
    marginBottom: 6,
  },
  statValue: { fontSize: 30, fontWeight: "800", letterSpacing: -0.5 },
  sectionHeader: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginBottom: 10,
  },
  sectionTitle: { fontSize: 17, fontWeight: "700" },
  viewAll: { fontSize: 13, fontWeight: "500" },
  emptyCard: { padding: 18, borderRadius: 16, alignItems: "center" },
  todayRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    padding: 14,
    borderRadius: 16,
    marginBottom: 8,
  },
  todayIcon: {
    width: 34,
    height: 34,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
  },
  todayMain: { flex: 1, gap: 2 },
  todayTitle: { fontSize: 15, fontWeight: "600" },
});
