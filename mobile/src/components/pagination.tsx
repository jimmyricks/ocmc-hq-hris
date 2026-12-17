import { ChevronLeft, ChevronRight } from "lucide-react-native";
import { Pressable, StyleSheet } from "react-native";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";

interface PaginationProps {
  page: number;
  pageSize: number;
  total: number;
  onPageChange: (page: number) => void;
  onPageSizeChange?: (pageSize: number) => void;
  pageSizeOptions?: number[];
  loading?: boolean;
}

function pageItems(page: number, pageCount: number): (number | "ellipsis")[] {
  if (pageCount <= 7) {
    return Array.from({ length: pageCount }, (_, i) => i + 1);
  }
  const items: (number | "ellipsis")[] = [1];
  const start = Math.max(2, page - 1);
  const end = Math.min(pageCount - 1, page + 1);
  if (start > 2) items.push("ellipsis");
  for (let p = start; p <= end; p++) items.push(p);
  if (end < pageCount - 1) items.push("ellipsis");
  items.push(pageCount);
  return items;
}

export function Pagination({
  page,
  pageSize,
  total,
  onPageChange,
  onPageSizeChange,
  pageSizeOptions,
  loading = false,
}: PaginationProps) {
  const primaryColor = useColor("primary");
  const primaryForeground = useColor("primaryForeground");
  const mutedColor = useColor("textMuted");
  const iconColor = useColor("icon");
  const borderColor = useColor("border");

  const pageCount = Math.max(1, Math.ceil(total / pageSize));
  const currentPage = Math.min(Math.max(1, page), pageCount);
  const startItem = total === 0 ? 0 : (currentPage - 1) * pageSize + 1;
  const endItem = Math.min(total, currentPage * pageSize);

  function goTo(target: number) {
    if (loading || target === currentPage) return;
    onPageChange(Math.min(Math.max(1, target), pageCount));
  }

  return (
    <View style={styles.container}>
      <View style={styles.topRow}>
        <Text variant="caption" style={styles.summary}>
          {total === 0 ? "No records" : `Showing ${startItem}–${endItem} of ${total}`}
        </Text>
        {onPageSizeChange && pageSizeOptions && pageSizeOptions.length > 0 ? (
          <View style={styles.sizeRow}>
            {pageSizeOptions.map((size) => {
              const active = size === pageSize;
              return (
                <Pressable
                  key={size}
                  disabled={loading}
                  onPress={() => {
                    if (!active) onPageSizeChange(size);
                  }}
                  style={[
                    styles.sizeButton,
                    { borderColor },
                    active && { backgroundColor: primaryColor, borderColor: primaryColor },
                  ]}
                >
                  <Text
                    variant="caption"
                    style={{
                      color: active ? primaryForeground : iconColor,
                      fontWeight: "600",
                      fontSize: 12,
                    }}
                  >
                    {size}
                  </Text>
                </Pressable>
              );
            })}
          </View>
        ) : null}
      </View>

      <View style={styles.controls}>
        <Pressable
          accessibilityLabel="Previous page"
          disabled={loading || currentPage <= 1}
          onPress={() => goTo(currentPage - 1)}
          style={[styles.navButton, { borderColor }, currentPage <= 1 && styles.disabled]}
        >
          <ChevronLeft size={18} color={currentPage <= 1 ? mutedColor : iconColor} />
        </Pressable>

        {pageItems(currentPage, pageCount).map((item, i) =>
          item === "ellipsis" ? (
            <Text key={`e${i}`} variant="caption" style={styles.ellipsis}>
              …
            </Text>
          ) : (
            <Pressable
              key={item}
              disabled={loading}
              onPress={() => goTo(item)}
              style={[
                styles.pageButton,
                { borderColor },
                item === currentPage && { backgroundColor: primaryColor, borderColor: primaryColor },
              ]}
            >
              <Text
                variant="caption"
                style={{
                  color: item === currentPage ? primaryForeground : undefined,
                  fontWeight: item === currentPage ? "700" : "500",
                }}
              >
                {item}
              </Text>
            </Pressable>
          ),
        )}

        <Pressable
          accessibilityLabel="Next page"
          disabled={loading || currentPage >= pageCount}
          onPress={() => goTo(currentPage + 1)}
          style={[styles.navButton, { borderColor }, currentPage >= pageCount && styles.disabled]}
        >
          <ChevronRight size={18} color={currentPage >= pageCount ? mutedColor : iconColor} />
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: 10,
    paddingTop: 12,
  },
  topRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 8,
  },
  summary: {
    flexShrink: 1,
  },
  sizeRow: {
    flexDirection: "row",
    gap: 6,
  },
  sizeButton: {
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 10,
    paddingVertical: 4,
    backgroundColor: "transparent",
  },
  controls: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
  },
  navButton: {
    width: 34,
    height: 34,
    borderWidth: 1,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
  },
  pageButton: {
    minWidth: 34,
    height: 34,
    borderWidth: 1,
    borderRadius: 8,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 8,
    backgroundColor: "transparent",
  },
  ellipsis: {
    paddingHorizontal: 2,
  },
  disabled: {
    opacity: 0.4,
  },
});
