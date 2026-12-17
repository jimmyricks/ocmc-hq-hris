import { useEffect, useMemo, useState } from "react";
import {
  FlatList,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
} from "react-native";
import { Stack, useLocalSearchParams, useRouter } from "expo-router";
import * as SecureStore from "expo-secure-store";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { ActionSheet } from "@/components/ui/action-sheet";
import { useBottomSheet } from "@/components/ui/bottom-sheet";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { SearchBar } from "@/components/ui/searchbar";
import { Skeleton } from "@/components/ui/skeleton";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";
import { UserAvatar } from "@/components/user-avatar";
import { ProjectFormSheet } from "@/components/projects/project-form-sheet";
import { ProjectMembersSheet } from "@/components/projects/project-members-sheet";
import { Ellipsis, Plus } from "lucide-react-native";
import { getProject, type Project } from "@/api/projects";
import { listAllTasks, type Task, type TaskListQuery } from "@/api/tasks";
import { ApiError } from "@/api/client";
import {
  isOverdue,
  TASK_STATE_COLUMNS,
  TASK_STATE_META,
  taskStateMeta,
  taskStateOf,
  formatDate,
} from "@/lib/display";
import { subscribeTaskChanges } from "@/lib/task-events";

const STATUS_FILTERS: { value: string; label: string }[] = TASK_STATE_COLUMNS.map(
  (value) => ({ value, label: TASK_STATE_META[value].label }),
);

type ViewMode = "list" | "kanban";

function MetaText({ children, danger = false }: { children: React.ReactNode; danger?: boolean }) {
  const mutedColor = useColor("textMuted");
  const errorColor = useColor("error");
  return (
    <Text
      variant="caption"
      style={{ color: danger ? errorColor : mutedColor, fontSize: 13 }}
    >
      {children}
    </Text>
  );
}

function TaskRow({ task, showProject = false }: { task: Task; showProject?: boolean }) {
  const router = useRouter();
  const due = formatDate(task.due_date);
  const overdue = isOverdue(task);
  const stateMeta = taskStateMeta(task);
  const meta = [
    showProject && task.project_name ? task.project_name : null,
    task.task_type_name || "Task",
    due ? `${overdue ? "Overdue · " : "Due "}${due}` : null,
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <Pressable onPress={() => router.push(`/task/${task.id}`)}>
      <Card
        style={{
          ...styles.taskRow,
          backgroundColor: `${stateMeta.fg}14`,
          borderLeftWidth: 4,
          borderLeftColor: stateMeta.fg,
        }}
      >
        <Text style={styles.taskTitle} numberOfLines={2}>
          {task.title ?? "Untitled task"}
        </Text>
        <MetaText danger={overdue}>{meta}</MetaText>
        {task.assignee_name ? (
          <UserAvatar
            name={task.assignee_name}
            avatarUrl={task.assignee_avatar_url}
            size={26}
          />
        ) : null}
      </Card>
    </Pressable>
  );
}

function KanbanCard({ task }: { task: Task }) {
  const router = useRouter();
  const mutedColor = useColor("textMuted");
  const errorColor = useColor("error");
  const due = formatDate(task.due_date);
  const overdue = isOverdue(task);
  const stateMeta = taskStateMeta(task);
  const meta = [
    task.task_type_name || "Task",
    due ? `${overdue ? "Overdue · " : "Due "}${due}` : null,
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <Pressable onPress={() => router.push(`/task/${task.id}`)}>
      <Card
        style={{
          ...styles.kanbanCard,
          backgroundColor: `${stateMeta.fg}14`,
          borderLeftWidth: 4,
          borderLeftColor: stateMeta.fg,
        }}
      >
        <Text style={styles.kanbanCardTitle} numberOfLines={2}>
          {task.title ?? "Untitled task"}
        </Text>
        <Text
          variant="caption"
          numberOfLines={1}
          style={{ fontSize: 13, color: overdue ? errorColor : mutedColor }}
        >
          {meta}
        </Text>
        {task.assignee_name ? (
          <UserAvatar
            name={task.assignee_name}
            avatarUrl={task.assignee_avatar_url}
            size={26}
          />
        ) : null}
      </Card>
    </Pressable>
  );
}

function errorMessage(e: unknown, fallback: string): string {
  return e instanceof ApiError ? e.message : fallback;
}

// Task list + kanban content. Fetching lives here so filter changes remount
// cleanly through React state rather than synchronous effect setState.
function TasksView({
  query,
  viewMode,
  isAll,
}: {
  query: TaskListQuery;
  viewMode: ViewMode;
  isAll: boolean;
}) {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [kanbanTasks, setKanbanTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const borderColor = useColor("border");

  const grouped = useMemo(() => {
    const map = new Map<string, Task[]>();
    for (const col of TASK_STATE_COLUMNS) map.set(col, []);
    for (const task of kanbanTasks) {
      const slug = taskStateOf(task);
      const key = (TASK_STATE_COLUMNS as readonly string[]).includes(slug) ? slug : "to_do";
      map.get(key)?.push(task);
    }
    return map;
  }, [kanbanTasks]);

  useEffect(() => {
    let cancelled = false;
    if (viewMode === "kanban") {
      listAllTasks(query)
        .then((items) => {
          if (cancelled) return;
          setKanbanTasks(items);
          setTasks([]);
          setError(null);
        })
        .catch((e) => {
          if (cancelled) return;
          setError(errorMessage(e, "Could not load tasks. Pull down to try again."));
          setKanbanTasks([]);
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    } else {
      listAllTasks(query)
        .then((items) => {
          if (cancelled) return;
          setTasks(items);
          setError(null);
        })
        .catch((e) => {
          if (cancelled) return;
          setError(errorMessage(e, "Could not load tasks. Pull down to try again."));
          setTasks([]);
        })
        .finally(() => {
          if (!cancelled) setLoading(false);
        });
    }
    return () => {
      cancelled = true;
    };
  }, [query, viewMode]);

  // Silent refresh when a task is created/edited/moved elsewhere in the app —
  // data swaps in place, no skeleton flash or scroll reset.
  useEffect(() => {
    return subscribeTaskChanges(() => {
      listAllTasks(query)
        .then((items) => {
          setError(null);
          if (viewMode === "kanban") {
            setKanbanTasks(items);
          } else {
            setTasks(items);
          }
        })
        .catch(() => {});
    });
  }, [query, viewMode]);

  async function handleRefresh() {
    setRefreshing(true);
    try {
      if (viewMode === "kanban") {
        setKanbanTasks(await listAllTasks(query));
      } else {
        setTasks(await listAllTasks(query));
      }
      setError(null);
    } catch (e) {
      setError(errorMessage(e, "Could not load tasks."));
    } finally {
      setRefreshing(false);
    }
  }

  const hasFilters = Boolean(query.search || (query.states && query.states.length > 0));
  const isEmpty = viewMode === "kanban" ? kanbanTasks.length === 0 : tasks.length === 0;

  if (loading) {
    return (
      <View style={styles.skeletonList}>
        {[0, 1, 2, 3, 4].map((i) => (
          <Skeleton key={i} height={86} style={styles.skeletonCard} />
        ))}
      </View>
    );
  }

  if (error && isEmpty) {
    return (
      <View style={styles.center}>
        <Text variant="subtitle" style={styles.errorTitle}>
          Something went wrong
        </Text>
        <Text variant="caption" style={styles.errorText}>
          {error}
        </Text>
        <Button onPress={() => void handleRefresh()}>Try again</Button>
      </View>
    );
  }

  if (viewMode === "kanban") {
    return (
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        style={styles.kanbanScroll}
        contentContainerStyle={styles.kanbanBoard}
      >
        {TASK_STATE_COLUMNS.map((slug) => {
          const columnTasks = grouped.get(slug) ?? [];
          const meta = TASK_STATE_META[slug];
          return (
            <View key={slug} style={styles.kanbanColumn}>
              <View style={styles.kanbanColumnHeader}>
                <View style={[styles.headerDot, { backgroundColor: meta.fg }]} />
                <Text style={styles.kanbanColumnTitle}>{meta.label}</Text>
                <Text variant="caption" style={{ fontSize: 13 }}>
                  {columnTasks.length}
                </Text>
              </View>
              <ScrollView
                style={styles.kanbanColumnScroll}
                contentContainerStyle={styles.kanbanColumnContent}
                showsVerticalScrollIndicator={false}
              >
                {columnTasks.map((task) => (
                  <KanbanCard key={task.id} task={task} />
                ))}
                {columnTasks.length === 0 ? (
                  <View style={[styles.kanbanEmpty, { borderColor }]}>
                    <Text variant="caption" style={{ fontSize: 13 }}>No tasks</Text>
                  </View>
                ) : null}
              </ScrollView>
            </View>
          );
        })}
      </ScrollView>
    );
  }

  return (
    <FlatList
      style={styles.list}
      contentContainerStyle={styles.listContent}
      data={tasks}
      keyExtractor={(item) => item.id}
      renderItem={({ item }) => <TaskRow task={item} showProject={isAll} />}
      refreshControl={
        <RefreshControl refreshing={refreshing} onRefresh={handleRefresh} />
      }
      ListEmptyComponent={
        <View style={styles.center}>
          <Text variant="caption" style={{ fontSize: 15 }}>
            {hasFilters ? "No tasks match your filters." : "No tasks yet."}
          </Text>
        </View>
      }
    />
  );
}

export default function ProjectTasksScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const projectId = id ?? "all";
  const isAll = projectId === "all";


  const [project, setProject] = useState<Project | null>(null);
  const [viewMode, setViewMode] = useState<ViewMode>("list");
  const [appliedSearch, setAppliedSearch] = useState("");
  const [statusFilters, setStatusFilters] = useState<string[]>([]);
  const [menuVisible, setMenuVisible] = useState(false);
  const [configureSession, setConfigureSession] = useState(0);
  const configureSheet = useBottomSheet();
  const membersSheet = useBottomSheet();
  const insets = useSafeAreaInsets();

  const primaryColor = useColor("primary");
  const primaryForeground = useColor("primaryForeground");
  const secondaryForeground = useColor("secondaryForeground");
  const borderColor = useColor("border");
  const backgroundColor = useColor("background");

  const query = useMemo<TaskListQuery>(
    () => ({
      project_id: isAll ? undefined : projectId,
      search: appliedSearch.trim() || undefined,
      states: statusFilters.length ? statusFilters : undefined,
    }),
    [isAll, projectId, appliedSearch, statusFilters],
  );

  const title = isAll ? "All Tasks" : (project?.name ?? "Project");

  // Load the project header info (name, color, type) for non-"all" views.
  useEffect(() => {
    if (isAll) return;
    let cancelled = false;
    getProject(projectId)
      .then((p) => {
        if (cancelled) return;
        setProject(p);
        if (p.name) {
          void SecureStore.setItemAsync(
            "last_accessed_project",
            JSON.stringify({ id: p.id, name: p.name }),
          ).catch(() => {});
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [isAll, projectId]);

  function toggleStatusFilter(value: string) {
    setStatusFilters((prev) =>
      prev.includes(value) ? prev.filter((s) => s !== value) : [...prev, value],
    );
  }

  return (
    <View style={[styles.screen, { backgroundColor }]}>
      <Stack.Screen options={{ headerShown: false }} />

      <View
        style={[
          styles.projectHeader,
          { backgroundColor, paddingTop: insets.top + 8 },
        ]}
      >
        <Text style={styles.projectHeaderTitle} numberOfLines={2}>
          {title}
        </Text>
        <View style={styles.projectHeaderActions}>
          <Button
            size="sm"
            icon={Plus}
            accessibilityLabel="New task"
            onPress={() =>
              router.push({
                pathname: "/task/new",
                params: isAll ? {} : { project_id: projectId },
              })
            }
            style={styles.headerActionButton}
          />
          <Button
            size="sm"
            variant="ghost"
            icon={Ellipsis}
            accessibilityLabel="Project actions"
            onPress={() => setMenuVisible(true)}
            style={styles.headerActionButton}
          />
        </View>
      </View>

      {/* Toolbar — search; view toggle lives in the navigation header */}
      <View style={styles.toolbar}>
        <SearchBar
          placeholder="Search tasks..."
          onSearch={(q) => setAppliedSearch(q.trim())}
          containerStyle={styles.searchBar}
        />
      </View>

      {/* Status filter chips — mobile equivalent of the web filter popover */}
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        style={styles.chipsScroll}
        contentContainerStyle={styles.chipsContent}
      >
        {STATUS_FILTERS.map((filter) => {
          const selected = statusFilters.includes(filter.value);
          return (
            <Pressable
              key={filter.value}
              onPress={() => toggleStatusFilter(filter.value)}
              style={[
                styles.chip,
                { borderColor },
                selected && {
                  backgroundColor: primaryColor,
                  borderColor: primaryColor,
                },
              ]}
            >
              <Text
                variant="caption"
                style={{
                  color: selected ? primaryForeground : secondaryForeground,
                  fontWeight: "600",
                  fontSize: 13,
                }}
              >
                {filter.label}
              </Text>
            </Pressable>
          );
        })}
      </ScrollView>

      <TasksView
        key={`${projectId}|${appliedSearch}|${statusFilters.join(",")}|${viewMode}`}
        query={query}
        viewMode={viewMode}
        isAll={isAll}
      />

      <ActionSheet
        visible={menuVisible}
        onClose={() => setMenuVisible(false)}
        title={title}
        options={[
          ...(!isAll
            ? [
                {
                  title: "Configure project",
                  disabled: !project,
                  onPress: () => {
                    setConfigureSession((value) => value + 1);
                    configureSheet.open();
                  },
                },
                {
                  title: "Add members",
                  onPress: membersSheet.open,
                },
              ]
            : []),
          {
            title: viewMode === "list" ? "Switch to Kanban view" : "Switch to list view",
            onPress: () => setViewMode(viewMode === "list" ? "kanban" : "list"),
          },
        ]}
      />

      {!isAll && project ? (
        <ProjectFormSheet
          key={`configure-${configureSession}`}
          isVisible={configureSheet.isVisible}
          onClose={configureSheet.close}
          project={project}
          onUpdated={(updated) => {
            setProject((current) => ({ ...(current ?? {}), ...updated }));
          }}
        />
      ) : null}
      {!isAll ? (
        <ProjectMembersSheet
          projectId={projectId}
          isVisible={membersSheet.isVisible}
          onClose={membersSheet.close}
        />
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
  },
  headerDot: {
    width: 12,
    height: 12,
    borderRadius: 6,
  },
  toolbar: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    paddingHorizontal: 16,
    paddingTop: 14,
    paddingBottom: 10,
  },
  searchBar: {
    flex: 1,
    borderRadius: 12,
    height: 40,
    paddingHorizontal: 12,
  },
  skeletonList: {
    paddingHorizontal: 16,
    paddingTop: 10,
    gap: 10,
  },
  skeletonCard: {
    borderRadius: 12,
  },
  projectHeader: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 16,
    paddingBottom: 10,
  },
  projectHeaderTitle: {
    flex: 1,
    fontSize: 20,
    lineHeight: 24,
    fontWeight: "700",
  },
  projectHeaderActions: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
  },
  headerActionButton: {
    width: 34,
    height: 34,
    paddingHorizontal: 0,
  },
  chipsScroll: {
    flexGrow: 0,
  },
  chipsContent: {
    gap: 8,
    paddingHorizontal: 16,
    paddingBottom: 10,
  },
  chip: {
    borderWidth: 1,
    borderRadius: 999,
    paddingHorizontal: 12,
    paddingVertical: 7,
    backgroundColor: "transparent",
  },
  list: {
    flex: 1,
  },
  listContent: {
    paddingHorizontal: 16,
    paddingBottom: 24,
    flexGrow: 1,
  },
  taskRow: {
    marginTop: 10,
    padding: 14,
    gap: 8,
    borderRadius: 12,
  },
  taskTitle: {
    fontSize: 16,
    fontWeight: "600",
    lineHeight: 21,
  },
  taskCardFooter: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginTop: 4,
  },
  taskFooterLeft: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  priorityDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  kanbanScroll: {
    flex: 1,
  },
  kanbanBoard: {
    flexDirection: "row",
    gap: 12,
    paddingHorizontal: 16,
    paddingBottom: 24,
  },
  kanbanColumn: {
    width: 272,
  },
  kanbanColumnScroll: {
    flex: 1,
  },
  kanbanColumnContent: {
    paddingBottom: 24,
  },
  kanbanColumnHeader: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingHorizontal: 4,
    paddingVertical: 6,
  },
  kanbanColumnTitle: {
    fontSize: 14,
    fontWeight: "700",
    flex: 1,
  },
  kanbanCard: {
    padding: 14,
    gap: 8,
    marginBottom: 10,
    borderRadius: 12,
  },
  kanbanCardTop: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  kanbanCardTitle: {
    fontSize: 15,
    fontWeight: "700",
    lineHeight: 20,
  },
  kanbanCardFooter: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginTop: 4,
  },
  kanbanAvatar: {
    width: 26,
    height: 26,
    borderRadius: 13,
    alignItems: "center",
    justifyContent: "center",
  },
  kanbanAvatarText: {
    fontSize: 11,
    fontWeight: "700",
  },
  kanbanCounts: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    flexShrink: 1,
  },
  kanbanCount: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
  },
  kanbanEmpty: {
    borderWidth: 1,
    borderStyle: "dashed",
    borderRadius: 12,
    padding: 16,
    alignItems: "center",
  },
  center: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
  },
  errorTitle: {
    marginBottom: 6,
  },
  errorText: {
    textAlign: "center",
    marginBottom: 16,
    fontSize: 15,
  },
});
