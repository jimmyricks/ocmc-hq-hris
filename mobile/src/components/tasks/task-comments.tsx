import { useState } from "react";
import { Pressable, StyleSheet } from "react-native";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Text } from "@/components/ui/text";
import { View } from "@/components/ui/view";
import { useColor } from "@/hooks/useColor";
import { MessageSquare, Pencil, Send, Trash2 } from "lucide-react-native";
import {
  addTaskComment,
  deleteTaskComment,
  updateTaskComment,
  type Comment,
} from "@/api/comments";
import type { TaskActivity } from "@/api/tasks";
import type { DirectoryUser } from "@/api/users";
import type { User } from "@/api/types";
import { absoluteApiUrl } from "@/api/config";
import { ApiError } from "@/api/client";
import { timeAgo } from "@/lib/display";
import { BORDER_RADIUS } from "@/theme/globals";

function humanizeSlug(slug: string | null | undefined): string {
  return (slug ?? "").replace(/[_-]+/g, " ").trim();
}

// Same verb mapping as activityActionText() in the web task detail modal.
function activityActionText(entry: {
  action: string | null;
  previous_state: string | null;
  next_state: string;
}): string {
  const verbs: Record<string, string> = {
    start: "started work",
    begin: "started work",
    submit: "submitted for review",
    submit_for_review: "submitted for review",
    approve: "approved the submission",
    revise: "sent it back for revision",
    request_changes: "requested changes",
    reject: "rejected the submission",
    close: "closed the task",
    reopen: "reopened the task",
    cancel: "cancelled the task",
    assign: "assigned the task",
  };
  if (entry.action && verbs[entry.action]) return verbs[entry.action];
  if (entry.previous_state) {
    return `moved it from ${humanizeSlug(entry.previous_state)} to ${humanizeSlug(entry.next_state)}`;
  }
  return `set it to ${humanizeSlug(entry.next_state)}`;
}

function activityTimestamp(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

function userName(users: DirectoryUser[], id: string, fallback?: string): string {
  const user = users.find((candidate) => candidate.id === id);
  return user ? user.full_name || user.username || user.email : fallback || "Unknown user";
}

function userInitials(name: string): string {
  return name
    .split(" ")
    .map((part) => part[0])
    .filter(Boolean)
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

export function TaskComments({
  taskId,
  comments,
  onCommentsChange,
  users,
  currentUser,
  activity,
}: {
  taskId: string;
  comments: Comment[];
  onCommentsChange: (comments: Comment[]) => void;
  users: DirectoryUser[];
  currentUser: User | null;
  activity: TaskActivity | null;
}) {
  const [commentBody, setCommentBody] = useState("");
  const [commentSending, setCommentSending] = useState(false);
  const [editingCommentId, setEditingCommentId] = useState<string | null>(null);
  const [editBody, setEditBody] = useState("");
  const [error, setError] = useState<string | null>(null);

  const mutedColor = useColor("textMuted");
  const errorColor = useColor("error");
  const primaryColor = useColor("primary");
  const secondaryColor = useColor("secondary");

  function report(e: unknown, fallback: string) {
    setError(e instanceof ApiError ? e.message : fallback);
  }

  async function sendComment() {
    if (!commentBody.trim()) return;
    setCommentSending(true);
    setError(null);
    try {
      const created = await addTaskComment(taskId, commentBody.trim());
      onCommentsChange([...comments, created]);
      setCommentBody("");
    } catch (e) {
      report(e, "Failed to add comment");
    } finally {
      setCommentSending(false);
    }
  }

  async function removeComment(commentId: string) {
    setError(null);
    try {
      await deleteTaskComment(taskId, commentId);
      onCommentsChange(comments.filter((comment) => comment.id !== commentId));
    } catch (e) {
      report(e, "Failed to delete comment");
    }
  }

  async function saveEdit(commentId: string) {
    if (!editBody.trim()) return;
    setError(null);
    try {
      const updated = await updateTaskComment(taskId, commentId, editBody.trim());
      onCommentsChange(comments.map((comment) => (comment.id === commentId ? updated : comment)));
      setEditingCommentId(null);
      setEditBody("");
    } catch (e) {
      report(e, "Failed to edit comment");
    }
  }

  return (
    <View style={styles.container}>
      {comments.length === 0 ? (
        <View style={styles.empty}>
          <MessageSquare size={28} color={mutedColor} />
          <Text variant="subtitle" style={{ marginTop: 10 }}>
            No comments yet
          </Text>
          <Text variant="caption" style={{ color: mutedColor, textAlign: "center", marginTop: 4 }}>
            Start the conversation with the project manager.
          </Text>
        </View>
      ) : (
        <View style={styles.list}>
          {comments.map((comment) => {
            const isOwn = comment.author_id === currentUser?.id;
            const name = userName(
              users,
              comment.author_id,
              comment.author_name || comment.author_username,
            );
            const author = users.find((u) => u.id === comment.author_id);
            const avatarUrl = author?.avatar_url || comment.author_avatar_url;
            return (
              <View
                key={comment.id}
                style={[styles.messageRow, isOwn && styles.messageRowOwn]}
              >
                <Avatar size={32}>
                  {avatarUrl ? (
                    <AvatarImage source={{ uri: absoluteApiUrl(avatarUrl) }} />
                  ) : null}
                  <AvatarFallback>{userInitials(name)}</AvatarFallback>
                </Avatar>
                <View style={[styles.messageBody, isOwn && { alignItems: "flex-end" }]}>
                  <Text style={styles.authorName}>{name}</Text>
                  {editingCommentId === comment.id ? (
                    <View style={{ width: "100%", gap: 8 }}>
                      <Input
                        type="textarea"
                        rows={2}
                        value={editBody}
                        onChangeText={setEditBody}
                        variant="outline"
                      />
                      <View style={{ flexDirection: "row", gap: 8 }}>
                        <Button
                          size="sm"
                          disabled={!editBody.trim()}
                          onPress={() => void saveEdit(comment.id)}
                        >
                          Save
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onPress={() => {
                            setEditingCommentId(null);
                            setEditBody("");
                          }}
                        >
                          Cancel
                        </Button>
                      </View>
                    </View>
                  ) : (
                    <View
                      style={[
                        styles.bubble,
                        { backgroundColor: isOwn ? primaryColor : secondaryColor },
                      ]}
                    >
                      <Text style={{ color: isOwn ? "#fff" : undefined, fontSize: 15 }}>
                        {comment.body}
                      </Text>
                    </View>
                  )}
                  <View style={styles.messageFooter}>
                    <Text variant="caption" style={{ color: mutedColor, fontSize: 12 }}>
                      {timeAgo(comment.created_at)}
                      {comment.is_edited ? " · edited" : ""}
                    </Text>
                    {isOwn && editingCommentId !== comment.id ? (
                      <View style={{ flexDirection: "row", gap: 12 }}>
                        <Pressable
                          accessibilityLabel="Edit comment"
                          onPress={() => {
                            setEditingCommentId(comment.id);
                            setEditBody(comment.body);
                          }}
                        >
                          <Pencil size={14} color={mutedColor} />
                        </Pressable>
                        <Pressable
                          accessibilityLabel="Delete comment"
                          onPress={() => void removeComment(comment.id)}
                        >
                          <Trash2 size={14} color={errorColor} />
                        </Pressable>
                      </View>
                    ) : null}
                  </View>
                </View>
              </View>
            );
          })}
        </View>
      )}

      {error ? (
        <Text variant="caption" style={{ color: errorColor }}>
          {error}
        </Text>
      ) : null}

      {/* Composer */}
      <View style={styles.composer}>
        <Input
          type="textarea"
          rows={2}
          placeholder="Write a comment..."
          value={commentBody}
          onChangeText={setCommentBody}
          variant="outline"
          containerStyle={{ flex: 1 }}
          rightComponent={
            commentBody.trim()
              ? (
                <Button
                  size="sm"
                  icon={Send}
                  onPress={() => void sendComment()}
                  disabled={commentSending}
                  loading={commentSending}
                  accessibilityLabel="Send comment"
                  style={styles.sendButton}
                />
              )
              : undefined
          }
        />
      </View>

      {activity && activity.entries.length > 0 ? (
        <View style={styles.activity}>
          <Text variant="subtitle" style={{ marginBottom: 8 }}>
            Activity
          </Text>
          {activity.entries.map((entry) => (
            <View key={entry.id} style={styles.activityRow}>
              <View style={[styles.activityDot, { backgroundColor: mutedColor }]} />
              <View style={{ flex: 1 }}>
                <Text style={{ fontSize: 14 }}>
                  <Text style={{ fontWeight: "600" }}>{entry.actor_name}</Text>
                  {"  "}
                  {activityActionText(entry)}
                </Text>
              </View>
              {entry.changed_at ? (
                <Text variant="caption" style={{ color: mutedColor, fontSize: 12 }}>
                  {activityTimestamp(entry.changed_at)}
                </Text>
              ) : null}
            </View>
          ))}
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: 14,
  },
  empty: {
    alignItems: "center",
    paddingVertical: 32,
  },
  list: {
    gap: 16,
  },
  messageRow: {
    flexDirection: "row",
    gap: 10,
    alignItems: "flex-start",
  },
  messageRowOwn: {
    flexDirection: "row-reverse",
  },
  messageBody: {
    flex: 1,
    gap: 4,
    alignItems: "flex-start",
  },
  authorName: {
    fontSize: 13,
    fontWeight: "600",
  },
  bubble: {
    borderRadius: BORDER_RADIUS,
    paddingHorizontal: 12,
    paddingVertical: 8,
    maxWidth: "100%",
  },
  messageFooter: {
    flexDirection: "row",
    alignItems: "center",
    gap: 10,
  },
  composer: {
    flexDirection: "row",
  },
  sendButton: {
    width: 32,
    height: 32,
    borderRadius: 16,
    paddingHorizontal: 0,
  },
  activity: {
    marginTop: 8,
    borderTopWidth: StyleSheet.hairlineWidth,
    borderTopColor: "rgba(0,0,0,0.1)",
    paddingTop: 12,
  },
  activityRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 8,
    paddingVertical: 5,
  },
  activityDot: {
    width: 6,
    height: 6,
    borderRadius: 3,
  },
});
