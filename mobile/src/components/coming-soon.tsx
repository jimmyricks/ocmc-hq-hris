import { StyleSheet } from "react-native";
import type { LucideIcon } from "lucide-react-native";
import { Icon } from "@/components/ui/icon";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";

interface ComingSoonProps {
  icon: LucideIcon;
  title: string;
  message?: string;
}

export function ComingSoon({ icon, title, message }: ComingSoonProps) {
  const mutedColor = useColor("textMuted");

  return (
    <View style={styles.container}>
      <Icon name={icon} size={40} color={mutedColor} />
      <Text variant="subtitle" style={styles.title}>
        {title}
      </Text>
      <Text variant="caption" style={styles.message}>
        {message ?? "This section is coming soon."}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
    gap: 8,
  },
  title: {
    marginTop: 8,
  },
  message: {
    textAlign: "center",
  },
});
