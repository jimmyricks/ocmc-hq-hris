<script lang="ts">
  import { onMount } from "svelte";
  import { ApiError } from "$lib/api/index.js";
  import {
    getAssistantConversation,
    getAssistantUsage,
    listAssistantConversations,
    sendAssistantMessage,
    type AssistantConversation,
    type AssistantConversationSummary,
    type AssistantUsage,
  } from "$lib/assistant/api.js";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { toast } from "$lib/notifications";

  import ArrowUpIcon from "@lucide/svelte/icons/arrow-up";
  import BotIcon from "@lucide/svelte/icons/bot";
  import ListTodoIcon from "@lucide/svelte/icons/list-checks";
  import MessageSquareTextIcon from "@lucide/svelte/icons/message-square-text";
  import PanelLeftIcon from "@lucide/svelte/icons/panel-left";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import SearchIcon from "@lucide/svelte/icons/search";
  import SendIcon from "@lucide/svelte/icons/send";
  import SparklesIcon from "@lucide/svelte/icons/sparkles";

  type ChatMessage = {
    id: string;
    role: "user" | "assistant";
    content: string;
  };

  const suggestions = [
    {
      label: "My Tasks",
      prompt: "What tasks are assigned to me?",
      icon: ListTodoIcon,
    },
    {
      label: "Submit Work",
      prompt: "Help me submit work for one of my tasks.",
      icon: SendIcon,
    },
    {
      label: "Review Submissions",
      prompt: "Show submissions waiting for my review.",
      icon: MessageSquareTextIcon,
    },
    {
      label: "Find a Project",
      prompt: "Find a project by name.",
      icon: SearchIcon,
    },
  ];

  const appState = useAppState();
  const workspaceContext = $derived(appState.workspaceContext);
  const activeWorkspaceId = $derived(
    workspaceContext?.active_workspace_id ?? null,
  );

  let conversations = $state<AssistantConversationSummary[]>([]);
  let usage = $state<AssistantUsage | null>(null);
  let selected = $state<AssistantConversation | null>(null);
  let messages = $state<ChatMessage[]>([]);
  let draft = $state("");
  let sending = $state(false);
  let loadingMeta = $state(true);
  let loadingConversation = $state(false);
  let confirmationToken = $state<string | null>(null);
  let pendingLabel = $state<string | null>(null);
  let mobileListOpen = $state(false);
  let messageCounter = 0;
  let threadRef = $state<HTMLDivElement | null>(null);
  let textareaRef = $state<HTMLTextAreaElement | null>(null);

  const workspaceMismatch = $derived(
    Boolean(selected && selected.workspace_id !== activeWorkspaceId),
  );
  const quotaExceeded = $derived(
    Boolean(usage && usage.messages_remaining <= 0),
  );
  const composerDisabled = $derived(
    sending || loadingConversation || workspaceMismatch || quotaExceeded,
  );

  function welcome(content = "What would you like to get done?") {
    return { id: "welcome", role: "assistant" as const, content };
  }

  function toChatMessage(message: {
    id: string;
    role: "user" | "assistant";
    content: string;
  }): ChatMessage {
    return { id: message.id, role: message.role, content: message.content };
  }

  function formatDate(value: string | null | undefined) {
    if (!value) return "";
    return new Intl.DateTimeFormat(undefined, {
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
    }).format(new Date(value));
  }

  function formatReset(value: string | null | undefined) {
    if (!value) return "";
    return new Intl.DateTimeFormat(undefined, {
      hour: "numeric",
      minute: "2-digit",
    }).format(new Date(value));
  }

  async function refreshMeta() {
    const [nextUsage, nextConversations] = await Promise.all([
      getAssistantUsage(),
      listAssistantConversations(1, 50),
    ]);
    usage = nextUsage;
    conversations = nextConversations.items;
  }

  async function loadConversation(conversationId: string) {
    const detail = await getAssistantConversation(conversationId);
    selected = detail;
    messages = detail.messages.map(toChatMessage);
    if (messages.length === 0) messages = [welcome()];
    return detail;
  }

  async function openConversation(item: AssistantConversationSummary) {
    if (sending) return;
    loadingConversation = true;
    mobileListOpen = false;
    try {
      await loadConversation(item.id);
      confirmationToken = null;
      pendingLabel = null;
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : "That conversation could not be loaded.",
      );
      void refreshMeta().catch(() => {});
    } finally {
      loadingConversation = false;
    }
  }

  function startNewChat() {
    if (sending) return;
    selected = null;
    messages = [welcome("New chat started. What would you like to work on?")];
    confirmationToken = null;
    pendingLabel = null;
    draft = "";
    mobileListOpen = false;
    textareaRef?.focus();
  }

  function choosePrompt(prompt: string) {
    draft = prompt;
    textareaRef?.focus();
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      if (event.isComposing || event.keyCode === 229) return;
      void send();
    }
  }

  function scrollToLatest() {
    requestAnimationFrame(() => {
      if (threadRef) threadRef.scrollTop = threadRef.scrollHeight;
    });
  }

  $effect(() => {
    messages.length;
    sending;
    scrollToLatest();
  });

  async function send() {
    const message = draft.trim();
    if (!message || sending || composerDisabled) return;

    const optimisticId = `pending-${Date.now()}`;
    messages = [...messages, { id: optimisticId, role: "user", content: message }];
    draft = "";
    sending = true;

    try {
      const response = await sendAssistantMessage({
        message,
        conversation_id: selected?.id,
        confirmation_token: confirmationToken ?? undefined,
      });
      await loadConversation(response.conversation_id);
      confirmationToken = response.confirmation_token ?? null;
      pendingLabel = response.pending_action?.label ?? null;
      usage = response.usage ?? usage;
      await refreshMeta().catch(() => {});
    } catch (error) {
      const copy =
        error instanceof ApiError
          ? error.message
          : "I couldn't reach the assistant service. Check that the backend is running and try again.";
      if (error instanceof ApiError && error.status === 409) {
        confirmationToken = null;
        pendingLabel = null;
      }
      if (error instanceof ApiError && error.status === 429) {
        void getAssistantUsage()
          .then((next) => (usage = next))
          .catch(() => {});
      }
      messages = [
        ...messages.filter((item) => item.id !== optimisticId),
        { id: `error-${Date.now()}`, role: "assistant", content: copy },
      ];
      if (selected) {
        void loadConversation(selected.id).catch(() => {});
      } else {
        void refreshMeta().catch(() => {});
      }
      toast.error("Assistant unavailable");
    } finally {
      sending = false;
      scrollToLatest();
    }
  }

  onMount(() => {
    messages = [welcome()];
    void refreshMeta()
      .catch((error) => {
        toast.error(
          error instanceof ApiError
            ? error.message
            : "Assistant conversations could not be loaded.",
        );
      })
      .finally(() => (loadingMeta = false));
  });
</script>

<div class="assistant-page">
  <aside
    class="conversation-panel"
    class:open={mobileListOpen}
    aria-label="Assistant Conversations"
  >
    <div class="panel-header">
      <div>
        <h1>AI Chatbot</h1>
        <p>Task help for your workspace</p>
      </div>
      <button type="button" onclick={startNewChat} disabled={sending} class="btn btn-outline border-base-300 btn-sm">
        <PlusIcon data-icon="inline-start" />
        New Chat
      </button>
    </div>

    {#if usage}
      <div class="usage-card">
        <div class="usage-row">
          <span>Today</span>
          <strong>{usage.messages_used}/{usage.message_limit}</strong>
        </div>
        <div
          class="usage-track"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={usage.message_limit}
          aria-valuenow={usage.messages_used}
        >
          <span
            class="usage-fill"
            style:width="{Math.min(100, (usage.messages_used / Math.max(usage.message_limit, 1)) * 100)}%"
          ></span>
        </div>
        <p class="usage-note">
          {usage.messages_remaining} messages left · resets {formatReset(usage.resets_at)}
        </p>
      </div>
    {/if}

    <div class="conversation-list">
      {#if loadingMeta}
        <p class="empty-state">Loading conversations…</p>
      {:else if conversations.length === 0}
        <p class="empty-state">
          No saved chats yet. Conversations are kept for seven days after the last message.
        </p>
      {:else}
        {#each conversations as item (item.id)}
          <button
            class="conversation-item"
            class:active={selected?.id === item.id}
            onclick={() => openConversation(item)}
            disabled={sending}
          >
            <span class="conversation-title">{item.title || "New conversation"}</span>
            <span class="conversation-meta">
              {item.workspace_name} · {formatDate(item.last_message_at)}
            </span>
          </button>
        {/each}
      {/if}
    </div>
  </aside>

  <section class="chat-panel" aria-labelledby="assistant-title">
    <header class="chat-header">
      <button type="button"
        class="btn btn-ghost btn-sm btn-square lg:hidden"
        aria-label={mobileListOpen ? "Hide conversations" : "Show conversations"}
        aria-expanded={mobileListOpen}
        onclick={() => (mobileListOpen = !mobileListOpen)}
      >
        <PanelLeftIcon />
      </button>
      <div class="chat-heading">
        <div class="chat-title-row">
          <BotIcon class="size-5 text-primary" />
          <h2 id="assistant-title">{selected?.title || "Assistant"}</h2>
        </div>
        <p class="chat-subtitle">
          {#if selected}
            {selected.workspace_name} · saved until {formatDate(selected.expires_at)}
          {:else}
            Start a chat to use project and task tools
          {/if}
        </p>
      </div>
      <button type="button" onclick={startNewChat} disabled={sending} class="btn btn-outline border-base-300 btn-sm">
        <PlusIcon data-icon="inline-start" />
        New Chat
      </button>
    </header>

    {#if workspaceMismatch}
      <div class="notice warning">
        This conversation belongs to {selected?.workspace_name}. Switch to that workspace to continue.
      </div>
    {/if}
    {#if quotaExceeded}
      <div class="notice warning">
        You have used today's assistant messages. The limit resets at {formatReset(usage?.resets_at)}.
      </div>
    {/if}
    {#if pendingLabel}
      <div class="notice info">
        Pending: {pendingLabel}. Reply “yes” to confirm or “cancel” to discard.
      </div>
    {/if}

    <div bind:this={threadRef} class="thread" aria-live="polite" aria-relevant="additions text">
      {#each messages as message (message.id)}
        <div class="message-row" class:user={message.role === "user"}>
          {#if message.role === "assistant"}
            <span class="avatar assistant-avatar">
              <SparklesIcon class="size-3.5" />
            </span>
          {/if}
          <div class="bubble">{message.content}</div>
        </div>
      {/each}

      {#if sending}
        <div class="message-row" aria-live="polite">
          <span class="avatar assistant-avatar">
            <SparklesIcon class="size-3.5" />
          </span>
          <div class="typing">
            <span></span><span></span><span></span>
            <span class="sr-only">Assistant Is Thinking</span>
          </div>
        </div>
      {/if}

      {#if messages.length <= 1}
        <div class="suggestions">
          <p>Try Asking</p>
          {#each suggestions as suggestion (suggestion.label)}
            <button class="suggestion" onclick={() => choosePrompt(suggestion.prompt)}>
              <suggestion.icon class="size-4" />
              {suggestion.label}
            </button>
          {/each}
        </div>
      {/if}
    </div>

    <form
      class="composer"
      onsubmit={(event) => {
        event.preventDefault();
        void send();
      }}
    >
      <textarea
        bind:this={textareaRef}
        bind:value={draft}
        onkeydown={handleKeydown}
        rows={2}
        maxlength={4000}
        placeholder={composerDisabled ? "Assistant is unavailable" : "Ask the assistant to do something…"}
        aria-label="Message the Assistant"
        class="textarea border-base-300 w-full textarea-sm"
        disabled={composerDisabled}
      ></textarea>
      <div class="composer-footer">
        <span>Enter to send · Shift+Enter for a new line</span>
        <button type="submit" aria-label="Send Message" disabled={composerDisabled || !draft.trim()} class="btn btn-primary btn-sm btn-square">
          <ArrowUpIcon />
        </button>
      </div>
    </form>
  </section>
</div>

<style>
  .assistant-page {
    display: grid;
    grid-template-columns: minmax(260px, 320px) minmax(0, 1fr);
    gap: 1rem;
    height: calc(100dvh - 8rem);
    min-height: 32rem;
  }

  .conversation-panel,
  .chat-panel {
    display: flex;
    min-height: 0;
    flex-direction: column;
    overflow: hidden;
    border: 1px solid var(--color-base-300);
    border-radius: var(--radius-box);
    background: var(--color-base-100);
  }

  .conversation-panel {
    background: var(--color-base-200);
  }

  .panel-header,
  .chat-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    border-bottom: 1px solid var(--color-base-300);
    padding: 1rem;
  }

  .panel-header h1 {
    font-size: 1.125rem;
    font-weight: 650;
    letter-spacing: -0.01em;
  }

  .panel-header p,
  .chat-subtitle,
  .usage-note,
  .composer-footer span,
  .empty-state {
    color: var(--color-base-content);
    opacity: 0.62;
    font-size: 0.75rem;
  }

  .usage-card {
    margin: 0.75rem;
    border: 1px solid var(--color-base-300);
    border-radius: var(--radius-box);
    background: var(--color-base-100);
    padding: 0.75rem;
  }

  .usage-row,
  .usage-note {
    display: flex;
    justify-content: space-between;
    gap: 0.75rem;
  }

  .usage-row strong {
    font-size: 0.8rem;
  }

  .usage-track {
    height: 0.375rem;
    margin: 0.55rem 0;
    overflow: hidden;
    border-radius: 999px;
    background: var(--color-base-300);
  }

  .usage-fill {
    display: block;
    height: 100%;
    border-radius: inherit;
    background: var(--color-primary);
  }

  .usage-note {
    margin: 0;
  }

  .conversation-list {
    min-height: 0;
    flex: 1;
    overflow-y: auto;
    padding: 0.5rem;
  }

  .conversation-item {
    display: flex;
    width: 100%;
    flex-direction: column;
    gap: 0.2rem;
    border: 1px solid transparent;
    border-radius: var(--radius-box);
    padding: 0.65rem 0.75rem;
    text-align: left;
  }

  .conversation-item:hover,
  .conversation-item.active {
    border-color: color-mix(in oklab, var(--color-primary) 35%, transparent);
    background: var(--color-base-100);
  }

  .conversation-title {
    overflow: hidden;
    font-size: 0.83rem;
    font-weight: 600;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .conversation-meta {
    color: var(--color-base-content);
    font-size: 0.72rem;
    opacity: 0.58;
  }

  .empty-state {
    padding: 0.75rem;
    line-height: 1.45;
  }

  .chat-header {
    min-height: 4.5rem;
  }

  .chat-heading {
    min-width: 0;
    flex: 1;
  }

  .chat-title-row {
    display: flex;
    align-items: center;
    gap: 0.5rem;
  }

  .chat-title-row h2 {
    overflow: hidden;
    font-size: 0.95rem;
    font-weight: 650;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .chat-subtitle {
    margin: 0.15rem 0 0 1.375rem;
  }

  .notice {
    margin: 0.75rem 1rem 0;
    border: 1px solid var(--color-base-300);
    border-radius: var(--radius-box);
    padding: 0.6rem 0.75rem;
    font-size: 0.8rem;
    line-height: 1.4;
  }

  .notice.warning {
    border-color: color-mix(in oklab, var(--color-warning) 45%, transparent);
    background: color-mix(in oklab, var(--color-warning) 10%, var(--color-base-100));
  }

  .notice.info {
    border-color: color-mix(in oklab, var(--color-primary) 35%, transparent);
    background: color-mix(in oklab, var(--color-primary) 8%, var(--color-base-100));
  }

  .thread {
    min-height: 0;
    flex: 1;
    overflow-y: auto;
    padding: 1rem;
    scrollbar-width: thin;
    scrollbar-color: var(--color-base-300) transparent;
  }

  .message-row {
    display: flex;
    gap: 0.65rem;
    margin-bottom: 0.9rem;
  }

  .message-row.user {
    justify-content: flex-end;
  }

  .avatar {
    display: inline-flex;
    width: 1.75rem;
    height: 1.75rem;
    flex-shrink: 0;
    align-items: center;
    justify-content: center;
    margin-top: 0.15rem;
    border-radius: 999px;
  }

  .assistant-avatar {
    background: color-mix(in oklab, var(--color-primary) 10%, var(--color-base-100));
    color: var(--color-primary);
  }

  .bubble {
    max-width: min(78%, 48rem);
    border-radius: var(--radius-box);
    padding: 0.7rem 0.85rem;
    font-size: 0.875rem;
    line-height: 1.55;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }

  .message-row.user .bubble {
    background: var(--color-primary);
    color: var(--color-primary-content);
  }

  .message-row:not(.user) .bubble {
    border: 1px solid var(--color-base-300);
    background: var(--color-base-100);
  }

  .typing {
    display: flex;
    align-items: center;
    gap: 0.3rem;
    border: 1px solid var(--color-base-300);
    border-radius: var(--radius-box);
    background: var(--color-base-100);
    padding: 0.7rem 0.85rem;
  }

  .typing span {
    width: 0.3rem;
    height: 0.3rem;
    border-radius: 999px;
    background: var(--color-base-content);
    opacity: 0.55;
    animation: pulse 900ms ease-in-out infinite alternate;
  }

  .typing span:nth-child(2) { animation-delay: 160ms; }
  .typing span:nth-child(3) { animation-delay: 320ms; }

  .suggestions {
    margin-top: 1rem;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
  }

  .suggestions > p {
    color: var(--color-base-content);
    font-size: 0.75rem;
    font-weight: 600;
    opacity: 0.6;
  }

  .suggestion {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    border: 1px solid var(--color-base-300);
    border-radius: var(--radius-box);
    background: var(--color-base-100);
    padding: 0.6rem 0.75rem;
    font-size: 0.82rem;
    font-weight: 550;
    text-align: left;
  }

  .suggestion:hover {
    border-color: color-mix(in oklab, var(--color-primary) 35%, transparent);
    background: var(--color-base-200);
  }

  .composer {
    border-top: 1px solid var(--color-base-300);
    padding: 0.75rem;
  }

  .composer :global(textarea) {
    min-height: 3.25rem;
    border: 0;
    background: transparent;
    box-shadow: none;
    font-size: 0.875rem;
  }

  .composer-footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    padding: 0.15rem 0.25rem 0;
  }

  .composer-footer span {
    font-size: 0.7rem;
  }

  @keyframes pulse {
    from { opacity: 0.3; transform: translateY(1px); }
    to { opacity: 0.9; transform: translateY(-1px); }
  }

  @media (max-width: 900px) {
    .assistant-page {
      grid-template-columns: 1fr;
      height: auto;
      min-height: calc(100dvh - 7rem);
    }

    .conversation-panel {
      display: none;
      max-height: 22rem;
    }

    .conversation-panel.open {
      display: flex;
    }

    .chat-panel {
      min-height: calc(100dvh - 10rem);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .typing span {
      animation: none;
    }
  }
</style>
