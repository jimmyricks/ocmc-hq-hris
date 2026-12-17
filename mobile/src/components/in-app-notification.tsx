import { useEffect, useRef, useState } from "react";
import { Animated, StyleSheet } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { BellRing } from "lucide-react-native";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";

export interface InAppNotification {
  title: string;
  body: string;
  key: number;
}

// Lightweight in-app banner that slides down from the top and dismisses
// itself after a few seconds — the in-app counterpart of a system notification.
export function InAppNotificationBanner({
  notification,
}: {
  notification: InAppNotification | null;
}) {
  const insets = useSafeAreaInsets();
  const cardColor = useColor("card");
  const borderColor = useColor("border");
  const primaryColor = useColor("primary");
  const [translateY] = useState(() => new Animated.Value(-120));
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (!notification) return;
    if (timer.current) clearTimeout(timer.current);
    translateY.stopAnimation();
    Animated.spring(translateY, {
      toValue: 0,
      useNativeDriver: true,
      tension: 80,
      friction: 11,
    }).start();
    timer.current = setTimeout(() => {
      Animated.timing(translateY, {
        toValue: -120,
        duration: 250,
        useNativeDriver: true,
      }).start();
    }, 3500);
    return () => {
      if (timer.current) clearTimeout(timer.current);
    };
  }, [notification, translateY]);

  return (
    <Animated.View
      pointerEvents="none"
      style={[
        styles.banner,
        {
          top: insets.top + 8,
          backgroundColor: cardColor,
          borderColor,
          transform: [{ translateY }],
        },
      ]}
    >
      <View style={[styles.iconChip, { backgroundColor: `${primaryColor}1f` }]}>
        <BellRing size={16} color={primaryColor} />
      </View>
      <View style={styles.textWrap}>
        <Text style={styles.title} numberOfLines={1}>
          {notification?.title ?? ""}
        </Text>
        <Text variant="caption" style={{ fontSize: 13 }} numberOfLines={2}>
          {notification?.body ?? ""}
        </Text>
      </View>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  banner: {
    position: "absolute",
    left: 16,
    right: 16,
    zIndex: 100,
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
    padding: 12,
    borderRadius: 16,
    borderWidth: 1,
    shadowColor: "#000",
    shadowOpacity: 0.12,
    shadowRadius: 12,
    shadowOffset: { width: 0, height: 4 },
    elevation: 6,
  },
  iconChip: {
    width: 34,
    height: 34,
    borderRadius: 10,
    alignItems: "center",
    justifyContent: "center",
  },
  textWrap: { flex: 1, gap: 1 },
  title: { fontSize: 14, fontWeight: "700" },
});
