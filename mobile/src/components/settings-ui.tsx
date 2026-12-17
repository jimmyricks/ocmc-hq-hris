import type { ReactNode } from "react";
import { Pressable, StyleSheet, type ViewStyle } from "react-native";
import { ChevronRight } from "lucide-react-native";
import type { LucideProps } from "lucide-react-native";
import { Card } from "@/components/ui/card";
import { Icon } from "@/components/ui/icon";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";
import { BORDER_RADIUS } from "@/theme/globals";

export function SettingsGroup({
  children,
  style,
}: {
  children: ReactNode;
  style?: ViewStyle;
}) {
  return <Card style={{ ...styles.group, ...style }}>{children}</Card>;
}

export function SettingsSection({
  title,
  children,
  footer,
}: {
  title?: string;
  children: ReactNode;
  footer?: string;
}) {
  return (
    <View style={styles.section}>
      {title ? (
        <Text variant="caption" style={styles.sectionTitle}>
          {title}
        </Text>
      ) : null}
      <SettingsGroup>{children}</SettingsGroup>
      {footer ? (
        <Text variant="caption" style={styles.sectionFooter}>
          {footer}
        </Text>
      ) : null}
    </View>
  );
}

export function SettingsRow({
  icon,
  label,
  detail,
  value,
  right,
  onPress,
  destructive = false,
  showSeparator = false,
  showChevron,
}: {
  icon?: React.ComponentType<LucideProps>;
  label: string;
  detail?: string;
  value?: string;
  right?: ReactNode;
  onPress?: () => void;
  destructive?: boolean;
  showSeparator?: boolean;
  showChevron?: boolean;
}) {
  const mutedColor = useColor("textMuted");
  const errorColor = useColor("error");
  const textColor = useColor("text");
  const separatorColor = useColor("input");
  const chevronVisible = showChevron ?? Boolean(onPress);

  return (
    <Pressable
      accessibilityRole={onPress ? "button" : undefined}
      accessibilityLabel={label}
      accessibilityHint={detail}
      onPress={onPress}
      disabled={!onPress}
      style={({ pressed }) => [styles.rowPressable, pressed && styles.pressed]}
    >
      <View style={styles.row}>
        {icon ? (
          <View style={styles.rowIcon}>
            <Icon
              name={icon}
              size={21}
              strokeWidth={2}
              color={destructive ? errorColor : textColor}
            />
          </View>
        ) : null}
        <View style={styles.rowBody}>
          <Text
            style={[
              styles.rowLabel,
              { color: destructive ? errorColor : textColor },
            ]}
          >
            {label}
          </Text>
          {detail ? (
            <Text variant="caption" style={styles.rowDetail}>
              {detail}
            </Text>
          ) : null}
        </View>
        {value ? (
          <Text variant="caption" style={styles.rowValue} numberOfLines={1}>
            {value}
          </Text>
        ) : null}
        {right}
        {chevronVisible ? (
          <Icon name={ChevronRight} size={20} color={mutedColor} strokeWidth={2} />
        ) : null}
      </View>
      {showSeparator ? (
        <View
          style={[
            styles.separator,
            {
              backgroundColor: separatorColor,
              left: icon ? 56 : 16,
            },
          ]}
        />
      ) : null}
    </Pressable>
  );
}

export const settingsContentStyle = {
  paddingHorizontal: 16,
  paddingTop: 4,
  paddingBottom: 40,
  gap: 22,
} satisfies ViewStyle;

const styles = StyleSheet.create({
  section: {
    gap: 8,
  },
  sectionTitle: {
    fontSize: 15,
    fontWeight: "500",
    paddingHorizontal: 12,
  },
  sectionFooter: {
    fontSize: 14,
    lineHeight: 20,
    paddingHorizontal: 12,
    paddingTop: 2,
  },
  group: {
    paddingHorizontal: 0,
    paddingVertical: 0,
    borderRadius: BORDER_RADIUS,
    overflow: "hidden",
    shadowOpacity: 0,
    elevation: 0,
    gap: 0,
  },
  rowPressable: {
    position: "relative",
  },
  pressed: {
    opacity: 0.68,
  },
  row: {
    minHeight: 58,
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 11,
  },
  rowIcon: {
    width: 28,
    alignItems: "center",
  },
  rowBody: {
    flex: 1,
    gap: 2,
    paddingRight: 4,
  },
  rowLabel: {
    fontSize: 16,
    fontWeight: "500",
    lineHeight: 21,
  },
  rowDetail: {
    fontSize: 14,
    lineHeight: 19,
  },
  rowValue: {
    fontSize: 15,
    flexShrink: 1,
  },
  separator: {
    position: "absolute",
    right: 0,
    bottom: 0,
    height: StyleSheet.hairlineWidth,
  },
});
