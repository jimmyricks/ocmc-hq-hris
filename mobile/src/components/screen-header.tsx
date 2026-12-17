import { Pressable, StyleSheet } from "react-native";
import { router } from "expo-router";
import { ChevronLeft } from "lucide-react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import type { ReactNode } from "react";
import { Icon } from "@/components/ui/icon";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";

interface ScreenHeaderProps {
  title: string;
  right?: ReactNode;
  back?: boolean;
  bordered?: boolean;
  backgroundColor?: string;
}

export function ScreenHeader({ title, right, back = false, bordered = false, backgroundColor }: ScreenHeaderProps) {
  const defaultBackgroundColor = useColor("background");
  const borderColor = useColor("border");
  const textColor = useColor("text");
  const insets = useSafeAreaInsets();

  return (
    <View
      style={[
        styles.header,
        {
          backgroundColor: backgroundColor ?? defaultBackgroundColor,
          borderBottomColor: borderColor,
          borderBottomWidth: bordered ? StyleSheet.hairlineWidth : 0,
          paddingTop: insets.top + 8,
        },
      ]}
    >
      <View style={styles.side}>
        {back ? (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Go back"
            onPress={() => router.back()}
            hitSlop={8}
            style={styles.backButton}
          >
            <Icon name={ChevronLeft} size={25} color={textColor} />
          </Pressable>
        ) : null}
      </View>
      <Text style={styles.title} numberOfLines={1}>
        {title}
      </Text>
      <View style={[styles.side, styles.right]}>{right}</View>
    </View>
  );
}

const styles = StyleSheet.create({
  header: {
    minHeight: 52,
    flexDirection: "row",
    alignItems: "center",
    paddingHorizontal: 12,
    paddingBottom: 8,
  },
  side: {
    width: 44,
  },
  right: {
    alignItems: "flex-end",
  },
  backButton: {
    width: 44,
    height: 40,
    justifyContent: "center",
  },
  title: {
    flex: 1,
    fontSize: 18,
    fontWeight: "700",
    textAlign: "center",
  },
});
