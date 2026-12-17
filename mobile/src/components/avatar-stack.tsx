import { StyleSheet } from "react-native";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { UserAvatar } from "@/components/user-avatar";
import { useColor } from "@/hooks/useColor";

export interface AvatarStackItem {
  user_id?: string | null;
  id?: string | null;
  name?: string | null;
  avatar_url?: string | null;
}

export function AvatarStack({
  members,
  size = 26,
  max = 4,
  borderColor,
}: {
  members: AvatarStackItem[];
  size?: number;
  max?: number;
  borderColor?: string;
}) {
  const secondaryColor = useColor("secondary");
  const secondaryForeground = useColor("secondaryForeground");
  const cardColor = useColor("card");
  const resolvedBorderColor = borderColor ?? cardColor;
  const visible = members.slice(0, max);
  const overflow = members.length - visible.length;

  if (members.length === 0) return null;

  return (
    <View style={styles.row}>
      {visible.map((member, index) => (
        <UserAvatar
          key={member.user_id ?? member.id ?? index}
          name={member.name}
          avatarUrl={member.avatar_url}
          size={size}
          style={{
            marginLeft: index === 0 ? 0 : -size * 0.32,
            borderWidth: 2,
            borderColor: resolvedBorderColor,
          }}
        />
      ))}
      {overflow > 0 ? (
        <View
          style={[
            styles.overflow,
            {
              width: size,
              height: size,
              borderRadius: size / 2,
              marginLeft: -size * 0.32,
              borderColor: resolvedBorderColor,
              backgroundColor: secondaryColor,
            },
          ]}
        >
          <Text style={{ color: secondaryForeground, fontSize: Math.max(10, size * 0.36), fontWeight: "700" }}>
            +{overflow}
          </Text>
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: "row",
    alignItems: "center",
  },
  overflow: {
    alignItems: "center",
    justifyContent: "center",
    borderWidth: 2,
  },
});
