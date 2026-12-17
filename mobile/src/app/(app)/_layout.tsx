import { Stack } from "expo-router";
import { useColor } from "@/hooks/useColor";
import { FIGTREE } from "@/theme/typography";

export default function AppLayout() {
  const backgroundColor = useColor("background");
  const groupedBackgroundColor = useColor("groupedBackground");
  const textColor = useColor("text");

  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor },
        headerTitleAlign: "center",
        headerTintColor: textColor,
        headerTitleStyle: {
          color: textColor,
          fontFamily: FIGTREE.bold,
          fontSize: 18,
        },
        headerBackButtonDisplayMode: "minimal",
        headerShadowVisible: false,
      }}
    >
      <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
      <Stack.Screen name="project/[id]" />
      <Stack.Screen name="task/[id]" options={{ title: "Task" }} />
      <Stack.Screen name="task/new" options={{ title: "New Task" }} />
      <Stack.Screen name="settings/profile" options={{ headerShown: false }} />
      <Stack.Screen name="settings/profile/edit" options={{ headerShown: false }} />
      <Stack.Screen
        name="settings/permissions"
        options={{
          title: "Access & Roles",
          headerStyle: { backgroundColor: groupedBackgroundColor },
        }}
      />
      <Stack.Screen
        name="settings/app-permissions"
        options={{
          title: "App Permissions",
          headerStyle: { backgroundColor: groupedBackgroundColor },
        }}
      />
      <Stack.Screen
        name="settings/notification-preferences"
        options={{
          title: "Notifications",
          headerStyle: { backgroundColor: groupedBackgroundColor },
        }}
      />
      <Stack.Screen name="settings/notifications" options={{ headerShown: false }} />
    </Stack>
  );
}
