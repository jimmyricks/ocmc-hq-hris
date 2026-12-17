import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Pressable,
  RefreshControl,
  ScrollView,
  SectionList,
  StyleSheet,
} from "react-native";
import { router } from "expo-router";
import {
  Banknote,
  Bell,
  BellRing,
  CalendarDays,
  ClipboardList,
  FolderKanban,
} from "lucide-react-native";
import {
  getNotificationTarget,
  listMyNotifications,
  markNotificationsRead,
  type NotificationCategory,
  type NotificationInboxItem,
} from "@/api/notifications";
import { API_BASE_URL } from "@/api/config";
import { ScreenHeader } from "@/components/screen-header";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";
import { timeAgo } from "@/lib/display";
import { withOpacity } from "@/theme/colors";

const PAGE_SIZE = 50;

type FilterValue = "all" | NotificationCategory;

const FILTERS: { value: FilterValue; label: string }[] = [
  { value: "all", label: "All" },
  { value: "project", label: "Projects" },
  { value: "task", label: "Tasks" },
  { value: "activity", label: "Activities" },
  { value: "payroll", label: "Payroll" },
];

const SECTION_ORDER = ["Today", "Yesterday", "Last 7 days", "Last 30 days", "Older"];

function notificationIso(value: string): string {
  return /z|[+-]\d{2}:?\d{2}$/i.test(value) ? value : `${value}Z`;
}

function parseNotificationDate(value: string): Date {
  return new Date(notificationIso(value));
}

function dayStart(date: Date): Date {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate());
}

function sectionTitleFor(value: string): string {
  const date = parseNotificationDate(value);
  if (Number.isNaN(date.getTime())) return "Older";
  const diffDays = Math.floor(
    (dayStart(new Date()).getTime() - dayStart(date).getTime()) / 86_400_000,
  );
  if (diffDays <= 0) return "Today";
  if (diffDays === 1) return "Yesterday";
  if (diffDays < 7) return "Last 7 days";
  if (diffDays < 30) return "Last 30 days";
  return "Older";
}

function actorInitials(name: string): string {
  return (
    name
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part.charAt(0).toUpperCase())
      .join("") || "?"
  );
}

function absoluteApiUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path;
  return `${API_BASE_URL}${path.startsWith("/") ? path : `/${path}`}`;
}

type MobileTargetRoute =
  | { pathname: "/task/[id]"; params: { id: string } }
  | { pathname: "/project/[id]"; params: { id: string } };

function mobileRouteForTarget(path: string): MobileTargetRoute | null {
  const taskMatch = path.match(/[?&]task=([^&]+)/);
  if (taskMatch) {
    return {
      pathname: "/task/[id]",
      params: { id: decodeURIComponent(taskMatch[1]) },
    };
  }
  if (path.startsWith("/project/")) {
    const id = path.split("?")[0].split("/")[2];
    if (id) return { pathname: "/project/[id]", params: { id } };
  }
  return null;
}

function categoryIcon(category: string | undefined) {
  switch (category) {
    case "project":
      return FolderKanban;
    case "task":
      return ClipboardList;
    case "activity":
      return CalendarDays;
    case "payroll":
      return Banknote;
    default:
      return BellRing;
  }
}

function NotificationRow({
  item,
  onOpen,
}: {
  item: NotificationInboxItem;
  onOpen: (item: NotificationInboxItem) => void;
}) {
  const textMutedColor = useColor("textMuted");
  const blueColor = useColor("blue");
  const greenColor = useColor("green");
  const tealColor = useColor("teal");
  const purpleColor = useColor("purple");
  const orangeColor = useColor("orange");

  const accentColor =
    item.category === "project"
      ? purpleColor
      : item.category === "task"
        ? blueColor
        : item.category === "activity"
          ? tealColor
          : item.category === "payroll"
            ? greenColor
            : orangeColor;
  const CategoryIcon = categoryIcon(item.category);
  const useActorAvatar = item.category === "task" && Boolean(item.actor_name);
  const iso = notificationIso(item.created_at);

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${item.is_read ? "" : "Unread. "}${item.message ?? "Notification"}`}
      onPress={() => onOpen(item)}
      style={styles.notificationPressable}
    >
      <View style={styles.notificationRow}>
        {useActorAvatar ? (
          <Avatar size={46}>
            {item.actor_avatar_url ? (
              <AvatarImage source={{ uri: absoluteApiUrl(item.actor_avatar_url) }} />
            ) : null}
            <AvatarFallback>{actorInitials(item.actor_name ?? "?")}</AvatarFallback>
          </Avatar>
        ) : (
          <View
            style={[
              styles.categoryIconWrap,
              { backgroundColor: withOpacity(accentColor, 0.14) },
            ]}
          >
            <Icon name={CategoryIcon} size={21} color={accentColor} />
          </View>
        )}

        <View style={styles.notificationBody}>
          <View style={styles.messageRow}>
            <Text
              style={[
                styles.message,
                { fontWeight: item.is_read ? "400" : "600" },
              ]}
              numberOfLines={4}
            >
              {item.message || "Notification"}
            </Text>
          </View>
          <Text variant="caption" style={[styles.timeText, { color: textMutedColor }]}>
            {timeAgo(iso)}
          </Text>
        </View>
      </View>
    </Pressable>
  );
}

function LoadingRows() {
  return (
    <View style={styles.loadingWrap}>
      {[0, 1, 2, 3].map((key) => (
        <View key={key} style={styles.skeletonRow}>
          <Skeleton width={44} height={44} variant="rounded" style={{ borderRadius: 22 }} />
          <View style={styles.skeletonTextWrap}>
            <Skeleton height={16} style={{ borderRadius: 6 }} />
            <Skeleton height={16} width="82%" style={{ borderRadius: 6 }} />
            <Skeleton height={14} width="30%" style={{ borderRadius: 6 }} />
          </View>
        </View>
      ))}
    </View>
  );
}

export default function NotificationsScreen() {
  const backgroundColor = useColor("background");
  const textMutedColor = useColor("textMuted");
  const errorColor = useColor("error");
  const [filter, setFilter] = useState<FilterValue>("all");
  const [items, setItems] = useState<NotificationInboxItem[]>([]);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const requestSeq = useRef(0);

  const fetchNotifications = useCallback(
    (cursor?: string) =>
      listMyNotifications({
        cursor,
        limit: PAGE_SIZE,
        category: filter === "all" ? undefined : filter,
      }),
    [filter],
  );

  const loadNotifications = useCallback(
    async (options: { cursor?: string; append?: boolean; refresh?: boolean } = {}) => {
      const request = ++requestSeq.current;
      if (options.append) setLoadingMore(true);
      else if (options.refresh) setRefreshing(true);
      else setLoading(true);
      try {
        const result = await fetchNotifications(options.cursor);
        if (request !== requestSeq.current) return;
        setItems((current) => {
          if (!options.append) return result.items;
          const seen = new Set(current.map((item) => item.id));
          return [...current, ...result.items.filter((item) => !seen.has(item.id))];
        });
        setNextCursor(result.next_cursor ?? null);
        setError(null);
      } catch (e) {
        if (request === requestSeq.current) {
          setError(e instanceof Error ? e.message : "Notifications could not be loaded.");
        }
      } finally {
        if (request === requestSeq.current) {
          setLoading(false);
          setRefreshing(false);
          setLoadingMore(false);
        }
      }
    },
    [fetchNotifications],
  );

  useEffect(() => {
    let cancelled = false;
    const request = ++requestSeq.current;
    fetchNotifications()
      .then((result) => {
        if (cancelled || request !== requestSeq.current) return;
        setItems(result.items);
        setNextCursor(result.next_cursor ?? null);
        setError(null);
      })
      .catch((e) => {
        if (cancelled || request !== requestSeq.current) return;
        setError(e instanceof Error ? e.message : "Notifications could not be loaded.");
      })
      .finally(() => {
        if (!cancelled && request === requestSeq.current) {
          setLoading(false);
          setRefreshing(false);
          setLoadingMore(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [fetchNotifications]);

  function handleFilterChange(value: FilterValue) {
    if (value === filter) return;
    setItems([]);
    setNextCursor(null);
    setError(null);
    setLoading(true);
    setFilter(value);
  }

  const sections = useMemo(() => {
    const grouped = new Map<string, NotificationInboxItem[]>();
    for (const item of items) {
      const title = sectionTitleFor(item.created_at);
      grouped.set(title, [...(grouped.get(title) ?? []), item]);
    }
    return SECTION_ORDER.filter((title) => grouped.has(title)).map((title) => ({
      title,
      data: grouped.get(title) ?? [],
    }));
  }, [items]);

  async function handleOpen(item: NotificationInboxItem) {
    setError(null);
    if (!item.is_read) {
      setItems((current) =>
        current.map((row) => (row.id === item.id ? { ...row, is_read: true } : row)),
      );
      try {
        await markNotificationsRead([item.id]);
      } catch {
        void loadNotifications({ refresh: true });
        return;
      }
    }

    try {
      const target = await getNotificationTarget(item.id);
      const route = mobileRouteForTarget(target.path);
      if (route) router.push(route);
      else setError("This notification does not have a mobile destination yet.");
    } catch {
      setError("The linked record is unavailable.");
    }
  }

  return (
    <View style={[styles.screen, { backgroundColor }]}>
      <ScreenHeader title="Notifications" />

      <View style={styles.filtersWrap}>
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.filtersContent}
        >
          {FILTERS.map((option) => (
            <Button
              key={option.value}
              size="sm"
              variant={filter === option.value ? "default" : "secondary"}
              onPress={() => handleFilterChange(option.value)}
              style={styles.filterButton}
              textStyle={styles.filterButtonText}
            >
              {option.label}
            </Button>
          ))}
        </ScrollView>
      </View>

      {error ? (
        <View style={styles.errorWrap}>
          <Text style={[styles.errorText, { color: errorColor }]}>{error}</Text>
        </View>
      ) : null}

      <SectionList
        sections={sections}
        keyExtractor={(item) => item.id}
        stickySectionHeadersEnabled={false}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={() => void loadNotifications({ refresh: true })}
            tintColor={textMutedColor}
          />
        }
        renderSectionHeader={({ section }) => (
          <Text style={styles.sectionTitle}>{section.title}</Text>
        )}
        renderItem={({ item }) => (
          <NotificationRow item={item} onOpen={(row) => void handleOpen(row)} />
        )}
        ListEmptyComponent={
          loading ? (
            <LoadingRows />
          ) : (
            <View style={styles.emptyState}>
              <Bell size={32} color={textMutedColor} />
              <Text variant="subtitle" style={styles.emptyTitle}>
                No notifications
              </Text>
              <Text variant="caption" style={styles.emptyMessage}>
                {filter === "all"
                  ? "You're all caught up."
                  : `No ${FILTERS.find((option) => option.value === filter)?.label.toLowerCase()} notifications yet.`}
              </Text>
            </View>
          )
        }
        ListFooterComponent={
          nextCursor ? (
            <View style={styles.footer}>
              {loadingMore ? (
                <Spinner size="sm" />
              ) : (
                <Button
                  variant="ghost"
                  size="sm"
                  onPress={() =>
                    void loadNotifications({ cursor: nextCursor, append: true })
                  }
                >
                  Load more
                </Button>
              )}
            </View>
          ) : undefined
        }
        contentContainerStyle={[
          styles.listContent,
          sections.length === 0 && styles.emptyListContent,
        ]}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
  },
  filtersWrap: {
    paddingVertical: 12,
  },
  filtersContent: {
    paddingHorizontal: 16,
    gap: 8,
    alignItems: "center",
  },
  filterButton: {
    paddingHorizontal: 18,
  },
  filterButtonText: {
    fontSize: 15,
  },
  errorWrap: {
    paddingHorizontal: 16,
    paddingBottom: 8,
  },
  errorText: {
    fontSize: 14,
  },
  listContent: {
    paddingBottom: 32,
  },
  emptyListContent: {
    flexGrow: 1,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: "700",
    paddingHorizontal: 16,
    paddingTop: 12,
    paddingBottom: 10,
  },
  notificationPressable: {
    paddingHorizontal: 16,
  },
  notificationRow: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 12,
    paddingVertical: 12,
  },
  categoryIconWrap: {
    width: 46,
    height: 46,
    borderRadius: 23,
    alignItems: "center",
    justifyContent: "center",
  },
  notificationBody: {
    flex: 1,
    gap: 5,
  },
  messageRow: {
    flexDirection: "row",
    alignItems: "flex-start",
    gap: 8,
  },
  message: {
    flex: 1,
    fontSize: 15,
    lineHeight: 21,
  },
  timeText: {
    fontSize: 14,
  },
  loadingWrap: {
    paddingHorizontal: 16,
    paddingTop: 8,
    gap: 14,
  },
  skeletonRow: {
    flexDirection: "row",
    gap: 12,
    alignItems: "flex-start",
  },
  skeletonTextWrap: {
    flex: 1,
    gap: 8,
  },
  emptyState: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 32,
    paddingTop: 96,
    gap: 8,
  },
  emptyTitle: {
    marginTop: 8,
  },
  emptyMessage: {
    fontSize: 15,
    textAlign: "center",
    lineHeight: 21,
  },
  footer: {
    alignItems: "center",
    paddingVertical: 18,
  },
});
