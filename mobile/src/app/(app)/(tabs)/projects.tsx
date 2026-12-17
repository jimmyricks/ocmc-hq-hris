import { useCallback, useEffect, useRef, useState } from "react";
import {
  FlatList,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
} from "react-native";
import { router } from "expo-router";
import { Layers, Plus } from "lucide-react-native";
import { useBottomSheet } from "@/components/ui/bottom-sheet";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { Spinner } from "@/components/ui/spinner";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { ScreenHeader } from "@/components/screen-header";
import { SearchBar } from "@/components/ui/searchbar";
import { ProjectFormSheet } from "@/components/projects/project-form-sheet";
import { AvatarStack } from "@/components/avatar-stack";
import { UserAvatar } from "@/components/user-avatar";
import { useColor } from "@/hooks/useColor";
import { useBottomTabOverflow } from "@/hooks/useBottomTabOverflow";
import { listAllProjects, type Project } from "@/api/projects";
import { useSession } from "@/lib/session";
import { listAllTasks, type Task } from "@/api/tasks";
import { ApiError } from "@/api/client";
import {
  formatDate,
  isOverdue,
  projectStatusMeta,
  projectTypeLabel,
  TASK_STATE_COLUMNS,
  TASK_STATE_META,
  taskStateOf,
} from "@/lib/display";


// Horizontal hero card, solid project color — mirrors the mockup's
// dashboard cards (status pill top-left, bold name, meta at bottom).
function ProjectHeroCard({ project }: { project: Project }) {
  const fallbackColor = useColor("textMuted");
  const color = project.color || fallbackColor;
  const statusMeta = projectStatusMeta(project.status);
  const start = formatDate(project.start_date);
  const end = formatDate(project.end_date);
  const dateRange = project.is_continuous
    ? "Ongoing"
    : start && end
      ? `${start} – ${end}`
      : start
        ? `From ${start}`
        : end
          ? `Until ${end}`
          : null;

  return (
    <Pressable
      onPress={() => router.push({ pathname: "/project/[id]", params: { id: project.id } })}
    >
      <View style={[styles.heroCard, { backgroundColor: color }]}>
        <View style={styles.heroTopRow}>
          <View style={styles.heroStatusPill}>
            <Text style={styles.heroStatusText}>{statusMeta.label}</Text>
          </View>
        </View>
        <Text style={styles.heroTitle} numberOfLines={2}>
          {project.name ?? "Untitled project"}
        </Text>
        <View style={styles.heroBottom}>
          {projectTypeLabel(project.project_type) ? (
            <Text style={styles.heroMetaText} numberOfLines={1}>
              {projectTypeLabel(project.project_type)}
            </Text>
          ) : null}
          {dateRange ? (
            <Text style={styles.heroMetaText} numberOfLines={1}>
              {dateRange}
            </Text>
          ) : null}
          <AvatarStack
            members={project.members ?? []}
            size={24}
            borderColor={color}
          />
        </View>
      </View>
    </Pressable>
  );
}

function AllTasksHeroCard() {
  const cardColor = useColor("card");
  const mutedColor = useColor("textMuted");
  return (
    <Pressable
      onPress={() => router.push({ pathname: "/project/[id]", params: { id: "all" } })}
    >
      <View style={[styles.heroCard, { backgroundColor: cardColor }]}>
        <Icon name={Layers} size={20} color={mutedColor} />
        <Text style={styles.heroTitleDark} numberOfLines={2}>
          All Tasks
        </Text>
        <View style={styles.heroBottom}>
          <Text variant="caption" style={{ fontSize: 13 }}>
            Across every project
          </Text>
        </View>
      </View>
    </Pressable>
  );
}

function TaskCard({ task, projectColor }: { task: Task; projectColor?: string }) {
  const mutedColor = useColor("textMuted");
  const errorColor = useColor("error");
  const due = formatDate(task.due_date);
  const overdue = isOverdue(task);
  const accent = projectColor || mutedColor;
  const meta = [
    task.task_type_name || "Task",
    due ? `${overdue ? "Overdue · " : "Due "}${due}` : null,
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <Pressable onPress={() => router.push(`/task/${task.id}`)}>
      <View
        style={[
          styles.taskCard,
          {
            backgroundColor: `${accent}14`,
            borderLeftColor: accent,
          },
        ]}
      >
        <Text style={styles.taskTitle} numberOfLines={2}>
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
      </View>
    </Pressable>
  );
}

function Screen({ children, right }: { children: React.ReactNode; right?: React.ReactNode }) {
  const backgroundColor = useColor("background");
  return (
    <View style={{ flex: 1, backgroundColor }}>
      <ScreenHeader title="Projects" right={right} />
      {children}
    </View>
  );
}

export default function ProjectsScreen() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [stateFilter, setStateFilter] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const requestSeq = useRef(0);

  const primaryColor = useColor("primary");
  const primaryForeground = useColor("primaryForeground");
  const secondaryForeground = useColor("secondaryForeground");
  const mutedColor = useColor("textMuted");
  const borderColor = useColor("border");
  const projectSheet = useBottomSheet();
  const tabOverflow = useBottomTabOverflow();
  const { user } = useSession();
  const canCreateProject = Boolean(
    user?.is_superuser ||
      user?.roles.includes("administrator") ||
      user?.roles.includes("project_manager"),
  );

  const load = useCallback(async () => {
    const seq = ++requestSeq.current;
    try {
      const [projectList, allTasks] = await Promise.all([
        listAllProjects(),
        listAllTasks({}),
      ]);
      if (seq !== requestSeq.current) return;
      setProjects(projectList);
      setTasks(allTasks);
      setError(null);
    } catch (e) {
      if (seq !== requestSeq.current) return;
      setError(
        e instanceof ApiError
          ? e.message
          : "Could not load projects. Pull down to try again.",
      );
    }
  }, []);

  useEffect(() => {
    let cancelled = false;
    const seq = ++requestSeq.current;
    Promise.all([listAllProjects(), listAllTasks({})])
      .then(([projectList, allTasks]) => {
        if (cancelled || seq !== requestSeq.current) return;
        setProjects(projectList);
        setTasks(allTasks);
      })
      .catch((e) => {
        if (cancelled || seq !== requestSeq.current) return;
        setError(
          e instanceof ApiError
            ? e.message
            : "Could not load projects. Pull down to try again.",
        );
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
    await load();
    setRefreshing(false);
  }

  const q = searchQuery.trim().toLowerCase();
  const filteredTasks = tasks.filter((task) => {
    if (stateFilter && taskStateOf(task) !== stateFilter) return false;
    if (!q) return true;
    return [task.title, task.project_name, task.task_type_name, task.assignee_name]
      .filter(Boolean)
      .some((field) => field!.toLowerCase().includes(q));
  });

  const projectColors = new Map(
    projects.map((project) => [project.id, project.color || mutedColor]),
  );

  const filters: { value: string | null; label: string }[] = [
    { value: null, label: "All" },
    ...TASK_STATE_COLUMNS.map((value) => ({ value, label: TASK_STATE_META[value].label })),
  ];

  const addProjectButton = canCreateProject ? (
    <Button
      size="sm"
      icon={Plus}
      onPress={projectSheet.open}
      accessibilityLabel="Add project"
      style={styles.headerActionButton}
    />
  ) : undefined;

  const listHeader = (
    <View>
      {/* Horizontal project hero cards */}
      <FlatList
        horizontal
        data={projects}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => <ProjectHeroCard project={item} />}
        ListFooterComponent={projects.length > 0 ? <AllTasksHeroCard /> : undefined}
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.heroList}
      />

      <Text variant="subtitle" style={styles.sectionTitle}>
        All Tasks
      </Text>

      <SearchBar
        placeholder="Search tasks..."
        onSearch={setSearchQuery}
        containerStyle={styles.searchBar}
      />

      {/* Status filter pills */}
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={styles.pillsRow}
      >
        {filters.map((filter) => {
          const active = stateFilter === filter.value;
          return (
            <Pressable
              key={filter.value ?? "all"}
              onPress={() => setStateFilter(filter.value)}
              style={[
                styles.pill,
                { borderColor },
                active && { backgroundColor: primaryColor, borderColor: primaryColor },
              ]}
            >
              <Text
                variant="caption"
                style={{
                  fontSize: 13,
                  fontWeight: "600",
                  color: active ? primaryForeground : secondaryForeground,
                }}
              >
                {filter.label}
              </Text>
            </Pressable>
          );
        })}
      </ScrollView>
    </View>
  );

  if (loading) {
    return (
      <Screen right={addProjectButton}>
        <View style={styles.center}>
          <Spinner size="lg" />
        </View>
      </Screen>
    );
  }

  if (error && projects.length === 0) {
    return (
      <Screen right={addProjectButton}>
        <View style={styles.center}>
          <Text variant="subtitle" style={{ marginBottom: 6 }}>
            Something went wrong
          </Text>
          <Text variant="caption" style={{ textAlign: "center", marginBottom: 16, fontSize: 15 }}>
            {error}
          </Text>
          <Button onPress={() => void handleRefresh()}>Try again</Button>
        </View>
      </Screen>
    );
  }

  return (
    <Screen right={addProjectButton}>
      <FlatList
        style={styles.list}
        contentContainerStyle={[styles.listContent, { paddingBottom: 24 + tabOverflow }]}
        data={filteredTasks}
        keyExtractor={(item) => item.id}
        renderItem={({ item }) => (
          <TaskCard task={item} projectColor={projectColors.get(item.project_id ?? "")} />
        )}
        ListHeaderComponent={listHeader}
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={handleRefresh} />
        }
        ListEmptyComponent={
          <View style={styles.emptyBox}>
            <Text variant="caption" style={{ fontSize: 15 }}>
              {stateFilter ? "No tasks match this filter." : "No tasks yet."}
            </Text>
          </View>
        }
      />

      <ProjectFormSheet
        isVisible={projectSheet.isVisible}
        onClose={projectSheet.close}
        onCreated={(project) => {
          setProjects((current) =>
            current.some((item) => item.id === project.id)
              ? current
              : [project, ...current],
          );
        }}
      />
    </Screen>
  );
}

const styles = StyleSheet.create({
  list: {
    flex: 1,
  },
  listContent: {
    paddingBottom: 24,
    flexGrow: 1,
  },
  heroList: {
    paddingHorizontal: 16,
    paddingTop: 8,
    paddingBottom: 4,
    gap: 12,
  },
  heroCard: {
    width: 210,
    height: 150,
    borderRadius: 16,
    padding: 14,
    justifyContent: "space-between",
  },
  heroTopRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  heroStatusPill: {
    backgroundColor: "rgba(255, 255, 255, 0.9)",
    borderRadius: 999,
    paddingHorizontal: 10,
    paddingVertical: 4,
  },
  heroStatusText: {
    fontSize: 11,
    fontWeight: "600",
    color: "#111827",
  },
  heroTitle: {
    fontSize: 17,
    fontWeight: "700",
    color: "#ffffff",
    lineHeight: 21,
  },
  heroTitleDark: {
    fontSize: 17,
    fontWeight: "700",
    lineHeight: 21,
  },
  heroBottom: {
    gap: 2,
  },
  heroMetaText: {
    fontSize: 12,
    fontWeight: "500",
    color: "rgba(255, 255, 255, 0.85)",
  },
  sectionTitle: {
    paddingHorizontal: 16,
    paddingTop: 18,
    paddingBottom: 4,
  },
  searchBar: {
    marginHorizontal: 16,
    marginBottom: 12,
    borderRadius: 12,
    height: 40,
    paddingHorizontal: 12,
  },
  pillsRow: {
    paddingHorizontal: 16,
    paddingVertical: 8,
    gap: 8,
    alignItems: "center",
  },
  pill: {
    borderWidth: 1,
    borderRadius: 999,
    paddingHorizontal: 14,
    paddingVertical: 7,
  },
  taskCard: {
    borderRadius: 12,
    padding: 14,
    marginHorizontal: 16,
    marginTop: 8,
    gap: 8,
    borderLeftWidth: 4,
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
  },
  taskFooterLeft: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
  },
  taskDueRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 4,
  },
  priorityDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  headerActionButton: {
    width: 34,
    height: 34,
    paddingHorizontal: 0,
  },
  center: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
  },
  emptyBox: {
    alignItems: "center",
    paddingVertical: 32,
  },
});
