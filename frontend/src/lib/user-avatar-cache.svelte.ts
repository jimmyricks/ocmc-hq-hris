import type { User } from "$lib/task-manager/types.js";

// Session-scoped, normalized cache of user avatar URLs keyed by user id.
// Every user-directory fetch feeds it, so any surface that only knows a user
// id (task assignee cells, kanban cards, comment authors) can render the
// photo without each API payload threading avatar fields.
const avatarByUserId = $state<Record<string, string | null>>({});

export function cacheUsers(users: Iterable<Partial<User> & { id?: string | null }>) {
  for (const user of users) {
    if (!user?.id) continue;
    if (user.avatar_url) {
      avatarByUserId[user.id] = user.avatar_url;
    } else if (!(user.id in avatarByUserId)) {
      // Remember the miss so a later fetch with an avatar can replace it,
      // without an earlier null clobbering a known avatar.
      avatarByUserId[user.id] = null;
    }
  }
}

export function cacheUserAvatar(userId: string, avatarUrl: string | null) {
  avatarByUserId[userId] = avatarUrl;
}

export function avatarUrlForUser(userId: string | null | undefined): string | undefined {
  if (!userId) return undefined;
  return avatarByUserId[userId] ?? undefined;
}
