<script lang="ts">
  import { Button } from "$lib/components/ui/button/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
  import * as Avatar from "$lib/components/ui/avatar/index.js";
  import { avatarUrlForUser } from "$lib/user-avatar-cache.svelte.js";
  import * as Bubble from "$lib/components/ui/bubble/index.js";
  import * as Empty from "$lib/components/ui/empty/index.js";
  import * as Message from "$lib/components/ui/message/index.js";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { toast } from "svelte-sonner";
  import { addTaskComment, deleteTaskComment, updateTaskComment } from "$lib/api/comments";
  import type { Comment, User } from "$lib/task-manager/types.js";
  import { timeAgo } from "$lib/task-manager/utils.js";

  import * as DropdownMenu from "$lib/components/ui/dropdown-menu/index.js";

  import SendIcon from "@lucide/svelte/icons/send";
  import MessageSquareIcon from "@lucide/svelte/icons/message-square";
  import Trash2Icon from "@lucide/svelte/icons/trash-2";
  import EllipsisIcon from "@lucide/svelte/icons/ellipsis";
  import PencilIcon from "@lucide/svelte/icons/pencil";

  interface Props {
    taskId: string;
    comments?: Comment[];
    users?: User[];
    currentUser?: User | null;
  }

  let {
    taskId,
    comments = $bindable([]),
    users = [],
    currentUser = null,
  }: Props = $props();

  let commentBody = $state("");
  let commentSending = $state(false);
  let editingCommentId = $state<string | null>(null);
  let editBody = $state("");

  function userName(id: string): string {
    const user = users.find((candidate) => candidate.id === id);
    return user ? user.full_name || user.email : id;
  }

  function userInitials(id: string): string {
    return userName(id)
      .split(" ")
      .map((part) => part[0])
      .filter(Boolean)
      .slice(0, 2)
      .join("")
      .toUpperCase();
  }

  async function sendComment() {
    if (!commentBody.trim()) return;
    commentSending = true;
    try {
      const created = await addTaskComment(taskId, commentBody.trim());
      comments = [...comments, created];
      commentBody = "";
    } catch (err: any) {
      toast.error(err.message || "Failed to add comment");
    } finally {
      commentSending = false;
    }
  }

  async function deleteComment(commentId: string) {
    try {
      await deleteTaskComment(taskId, commentId);
      comments = comments.filter((comment) => comment.id !== commentId);
    } catch (err: any) {
      toast.error(err.message || "Failed to delete comment");
    }
  }

  function startEditComment(commentId: string, body: string) {
    editingCommentId = commentId;
    editBody = body;
  }

  function cancelEditComment() {
    editingCommentId = null;
    editBody = "";
  }

  async function saveEditComment(commentId: string) {
    if (!editBody.trim()) return;
    try {
      const updated = await updateTaskComment(
        taskId,
        commentId,
        editBody.trim(),
      );
      comments = comments.map((comment) =>
        comment.id === commentId ? updated : comment,
      );
      cancelEditComment();
    } catch (err: any) {
      toast.error(err.message || "Failed to edit comment");
    }
  }
</script>

<div class="flex flex-col gap-3">
  {#if comments.length === 0}
    <Empty.Root class="py-10">
      <Empty.Header>
        <Empty.Media variant="icon">
          <MessageSquareIcon aria-hidden="true" />
        </Empty.Media>
        <Empty.Title>No comments yet</Empty.Title>
        <Empty.Description>
          Start the conversation with the project manager.
        </Empty.Description>
      </Empty.Header>
    </Empty.Root>
  {:else}
    <div class="comment-scroll flex flex-col gap-4">
      {#each comments as comment (comment.id)}
        {@const isOwn = comment.author_id === currentUser?.id}
        <Message.Root align={isOwn ? "end" : "start"}>
          <Message.Avatar>
            {@const authorAvatar = avatarUrlForUser(comment.author_id)}
            <Avatar.Root>
              {#if authorAvatar}
                <Avatar.Image src={authorAvatar} alt={userName(comment.author_id)} />
              {/if}
              <Avatar.Fallback seed={userName(comment.author_id)}>{userInitials(comment.author_id)}</Avatar.Fallback>
            </Avatar.Root>
          </Message.Avatar>
          <Message.Content>
            <Message.Header>{userName(comment.author_id)}</Message.Header>
            {#if editingCommentId === comment.id}
              <div class="flex flex-col gap-2 px-3">
                <Textarea
                  class="min-h-12 resize-none"
                  rows={2}
                  aria-label="Edit comment"
                  bind:value={editBody}></Textarea>
                <div class="flex gap-2">
                  <Button size="sm"
                    onclick={() => saveEditComment(comment.id)}
                    disabled={!editBody.trim()}
                  >
                    Save
                  </Button>
                  <Button variant="ghost" size="sm"
                    onclick={cancelEditComment}
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            {:else}
              <Bubble.Root variant={isOwn ? "default" : "muted"}>
                <Bubble.Content class="whitespace-pre-wrap">
                  {comment.body}
                </Bubble.Content>
              </Bubble.Root>
            {/if}
            <Message.Footer>
              <time class="text-foreground/50"
                >{timeAgo(comment.created_at)}</time
              >
              {#if isOwn && editingCommentId !== comment.id}
                <DropdownMenu.DropdownMenu>
                  <DropdownMenu.DropdownMenuTrigger
                    class="ml-1 grid size-5 place-items-center rounded-md text-foreground/40 hover:bg-muted hover:text-foreground"
                    aria-label="Comment Options"
                  >
                    <EllipsisIcon class="size-3.5" />
                  </DropdownMenu.DropdownMenuTrigger>
                  <DropdownMenu.DropdownMenuContent align="end" class="w-32">
                    <DropdownMenu.DropdownMenuItem
                      onclick={() => startEditComment(comment.id, comment.body)}
                    >
                      <PencilIcon class="size-4" />
                      Edit
                    </DropdownMenu.DropdownMenuItem>
                    <DropdownMenu.DropdownMenuItem
                      variant="destructive"
                      onclick={() => deleteComment(comment.id)}
                    >
                      <Trash2Icon class="size-4" />
                      Delete
                    </DropdownMenu.DropdownMenuItem>
                  </DropdownMenu.DropdownMenuContent>
                </DropdownMenu.DropdownMenu>
              {/if}
            </Message.Footer>
          </Message.Content>
        </Message.Root>
      {/each}
    </div>
  {/if}

  <div class="relative">
    <Textarea
      class="min-h-12 resize-none pr-12 text-sm"
      aria-label="Write a comment"
      placeholder="Write a comment..."
      bind:value={commentBody}
      onkeydown={(event) => {
        if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
          event.preventDefault();
          sendComment();
        }
      }}></Textarea>
    <Button size="icon-sm"
      class="absolute bottom-2 right-2"
      onclick={sendComment}
      disabled={!commentBody.trim() || commentSending}
      aria-label="Send Comment"
    >
      {#if commentSending}
        <Spinner class="size-3" />
      {:else}
        <SendIcon class="size-4" />
      {/if}
    </Button>
  </div>
</div>

<style>
  .comment-scroll {
    max-height: 50dvh;
    overflow-y: auto;
    border-radius: 8px;
  }
</style>
