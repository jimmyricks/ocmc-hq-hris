import { Stack, useLocalSearchParams } from "expo-router";
import { TaskDetailView } from "@/components/tasks/task-detail";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";

export default function TaskDetailScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const backgroundColor = useColor("background");

  return (
    <View style={{ flex: 1, backgroundColor }}>
      <Stack.Screen options={{ title: "Task" }} />
      {id ? <TaskDetailView taskId={id} /> : null}
    </View>
  );
}
