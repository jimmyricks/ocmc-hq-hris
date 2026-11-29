<script lang="ts">
  import { ApiError } from "$lib/api/index.js";
  import {
    sendAssistantMessage,
    type AssistantMessage,
  } from "$lib/assistant/api.js";
  import { Textarea } from "$lib/components/ui/textarea/index.js";
  import { toast } from "$lib/notifications";

  import ArrowUpIcon from "@lucide/svelte/icons/arrow-up";
  import ArrowUpRightIcon from "@lucide/svelte/icons/arrow-up-right";
  import BotIcon from "@lucide/svelte/icons/bot";
  import FolderPlusIcon from "@lucide/svelte/icons/folder-plus";
  import ListTodoIcon from "@lucide/svelte/icons/list-todo";
  import MessageSquareTextIcon from "@lucide/svelte/icons/message-square-text";
  import PlusIcon from "@lucide/svelte/icons/plus";
  import SearchIcon from "@lucide/svelte/icons/search";
  import SparklesIcon from "@lucide/svelte/icons/sparkles";
  import XIcon from "@lucide/svelte/icons/x";

  type ChatMessage = AssistantMessage & {
    id: string;
  };

  const suggestions = [
    {
      label: "Find a Project",
      prompt: "Find a project by name.",
      icon: SearchIcon,
    },
    {
      label: "Create a Project",
      prompt: "Help me create a new project.",
      icon: FolderPlusIcon,
    },
    {
      label: "Create a Task",
      prompt: "Help me create a task.",
      icon: ListTodoIcon,
    },
    {
      label: "Assign Work",
      prompt: "Help me assign a task to a teammate.",
      icon: MessageSquareTextIcon,
    },
  ];

  let open = $state(false);
  let draft = $state("");
  let sending = $state(false);
  let conversationId = $state<string>(createConversationId());
  let confirmationToken = $state<string | null>(null);
  let messageCounter = 0;
  let textareaRef = $state<HTMLTextAreaElement | null>(null);
  let threadRef = $state<HTMLDivElement | null>(null);
  let messages = $state<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      content: "Hi. I can help you find and manage projects and tasks.",
    },
  ]);

  function createConversationId() {
    return globalThis.crypto?.randomUUID?.() ?? `chat-${Date.now()}`;
  }

  function makeMessage(
    role: AssistantMessage["role"],
    content: string,
  ): ChatMessage {
    messageCounter += 1;
    return { id: `${Date.now()}-${messageCounter}`, role, content };
  }

  function scrollToLatest() {
    requestAnimationFrame(() => {
      if (threadRef) threadRef.scrollTop = threadRef.scrollHeight;
    });
  }

  $effect(() => {
    messages.length;
    sending;
    if (open) scrollToLatest();
  });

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

  function startNewChat() {
    if (sending) return;
    conversationId = createConversationId();
    confirmationToken = null;
    messageCounter = 0;
    messages = [
      {
        id: "welcome",
        role: "assistant",
        content: "New chat started. What would you like to work on?",
      },
    ];
    draft = "";
  }

  async function send() {
    const message = draft.trim();
    if (!message || sending) return;

    const history = messages
      .filter((item) => item.id !== "welcome")
      .slice(-12)
      .map(({ role, content }) => ({ role, content }));
    messages.push(makeMessage("user", message));
    draft = "";
    sending = true;

    try {
      const response = await sendAssistantMessage({
        message,
        conversation_id: conversationId,
        history,
        confirmation_token: confirmationToken ?? undefined,
      });
      conversationId = response.conversation_id || conversationId;
      confirmationToken = response.confirmation_token ?? null;
      messages.push(makeMessage("assistant", response.answer));
    } catch (error) {
      const notConfigured = error instanceof ApiError && error.status === 503;
      const confirmationExpired =
        error instanceof ApiError && error.status === 409;
      const copy =
        error instanceof ApiError
          ? error.message
          : "I couldn't reach the assistant service. Check that the backend is running and try again.";
      if (confirmationExpired) confirmationToken = null;
      messages.push(makeMessage("assistant", copy));
      if (!notConfigured) toast.error("Assistant service unavailable");
    } finally {
      sending = false;
      scrollToLatest();
    }
  }
</script>

<div class="assistant-dock">
  <section
    id="assistant-chat-panel"
    class="assistant-panel flex flex-col gap-0 overflow-hidden border border-base-300 bg-base-100 text-base-content"
    aria-labelledby="assistant-chat-title"
    hidden={!open}
  >
    <header
      class="assistant-header border-b border-base-300/70 px-4 pb-3 pt-4 sm:px-5"
    >
      <div class="flex items-start gap-3">
        <div
          class="assistant-mark flex size-10 shrink-0 items-center justify-center rounded-lg"
        >
          <BotIcon class="size-5" />
        </div>
        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-center gap-2">
            <h2
              id="assistant-chat-title"
              class="text-sm font-semibold tracking-tight"
            >
              OCMC Assistant
            </h2>
            <span
              class="setup-badge rounded-md px-2 py-0.5 text-xs font-medium tracking-normal"
            >
              Projects &amp; Tasks
            </span>
          </div>
        </div>
        <div class="flex shrink-0 items-center gap-1">
          <button
            type="button"
            class="btn btn-ghost btn-sm btn-square text-base-content/60"
            aria-label="Start a New Chat"
            onclick={startNewChat}
            disabled={sending}
          >
            <PlusIcon />
          </button>
          <button
            type="button"
            class="btn btn-ghost btn-sm btn-square text-base-content/60"
            aria-label="Close Chat"
            onclick={() => (open = false)}
          >
            <XIcon />
          </button>
        </div>
      </div>
    </header>

    <div
      bind:this={threadRef}
      class="assistant-thread flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto px-4 py-4 sm:px-5"
      aria-live="polite"
      aria-relevant="additions text"
    >
      {#each messages as message (message.id)}
        <div
          class="message-row flex gap-2.5"
          class:user-message={message.role === "user"}
        >
          {#if message.role === "assistant"}
            <span
              class="message-avatar assistant-avatar mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-full"
            >
              <SparklesIcon class="size-3.5" />
            </span>
          {/if}
          <div
            class="message-bubble max-w-[88%] rounded-lg px-3.5 py-3 text-sm leading-relaxed"
          >
            {message.content}
          </div>
        </div>
      {/each}

      {#if sending}
        <div class="flex items-center gap-2.5" aria-live="polite">
          <span
            class="message-avatar assistant-avatar flex size-7 items-center justify-center rounded-full"
          >
            <SparklesIcon class="size-3.5" />
          </span>
          <div
            class="flex items-center gap-1 rounded-lg border border-base-300/70 bg-base-100 px-3.5 py-3"
          >
            <span class="typing-dot"></span>
            <span class="typing-dot delay-one"></span>
            <span class="typing-dot delay-two"></span>
            <span class="sr-only">Assistant Is Thinking</span>
          </div>
        </div>
      {/if}

      {#if messages.length === 1}
        <div class="mt-2 flex flex-col gap-2">
          <p
            class="px-1 text-xs font-semibold tracking-normal text-base-content/60"
          >
            Try Asking
          </p>
          {#each suggestions as suggestion (suggestion.label)}
            <button
              class="suggestion-row flex items-center gap-2.5 rounded-md border border-base-300/70 bg-base-100 px-3 py-2.5 text-left text-xs font-medium transition hover:border-primary/30 hover:bg-base-200/50"
              onclick={() => choosePrompt(suggestion.prompt)}
            >
              <suggestion.icon class="size-4 text-primary" />
              {suggestion.label}
              <ArrowUpRightIcon class="ml-auto size-3.5 text-base-content/60" />
            </button>
          {/each}
        </div>
      {/if}
    </div>

    <div class="border-t border-base-300/70 bg-base-100/90 p-3 sm:p-4">
      <form
        class="composer rounded-lg border border-base-300/80 bg-base-200 p-2"
        onsubmit={(event) => {
          event.preventDefault();
          void send();
        }}
      >
        <Textarea
          bind:ref={textareaRef}
          bind:value={draft}
          onkeydown={handleKeydown}
          rows={2}
          maxlength={4000}
          placeholder="Ask about work, or describe an action…"
          aria-label="Message the OCMC Assistant"
          class="min-h-[58px] border-0 bg-transparent px-2 py-1 text-sm shadow-none"
          disabled={sending}
        />
        <div class="flex items-center justify-between gap-2 px-1 pb-0.5">
          <span class="text-xs text-base-content/60">
            Enter to send · Shift+Enter for a new line
          </span>
          <button
            type="submit"
            class="btn btn-primary btn-sm btn-square send-button size-8 rounded-md"
            aria-label="Send Message"
            disabled={!draft.trim() || sending}
          >
            <ArrowUpIcon />
          </button>
        </div>
      </form>
      <p class="mt-2 text-center text-xs leading-relaxed text-base-content/60">
        Reply yes to confirm a proposed change, or cancel to discard it.
      </p>
    </div>
  </section>

  <button
    type="button"
    class="btn btn-primary btn-sm launcher-button gap-2 rounded-lg px-3.5 shadow-lg"
    aria-label={open ? "Close OCMC assistant" : "Open OCMC assistant"}
    aria-expanded={open}
    aria-controls="assistant-chat-panel"
    onclick={() => (open = !open)}
  >
    <span
      class="launcher-icon flex size-7 items-center justify-center rounded-md"
    >
      <SparklesIcon class="size-4" />
    </span>
    <span>{open ? "Close chat" : "Ask HQ"}</span>
  </button>
</div>

<style>
  .assistant-dock {
    position: fixed;
    right: 1.25rem;
    bottom: 1.25rem;
    z-index: 40;
  }

  .assistant-panel {
    position: absolute;
    right: 0;
    bottom: calc(100% + 0.75rem);
    width: min(420px, calc(100vw - 2.5rem));
    height: min(640px, calc(100dvh - 6.5rem));
    min-height: min(420px, calc(100dvh - 6.5rem));
    border-radius: var(--radius-box);
    box-shadow: var(--shadow-xl);
    animation: chat-enter 160ms ease-out;
  }

  .assistant-panel[hidden] {
    display: none;
  }

  :global(.launcher-button) {
    background: var(--color-primary);
    color: var(--color-primary-content);
    box-shadow: var(--shadow-xl);
  }

  :global(.launcher-button:hover:not(:disabled)) {
    background: color-mix(
      in oklab,
      var(--color-primary) 88%,
      var(--color-base-100)
    );
  }

  .launcher-icon {
    background: color-mix(
      in oklab,
      var(--color-primary-content) 14%,
      transparent
    );
  }

  .assistant-mark {
    background: color-mix(
      in oklab,
      var(--color-primary) 10%,
      var(--color-base-100)
    );
    color: var(--color-primary);
  }

  .setup-badge {
    background: var(--color-base-200);
    color: var(--color-base-content);
  }

  .assistant-thread {
    background: var(--color-base-200);
    scrollbar-width: thin;
    scrollbar-color: var(--color-base-300) transparent;
  }

  .message-row.user-message {
    justify-content: flex-end;
  }

  .message-bubble {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }

  .assistant-avatar {
    background: color-mix(
      in oklab,
      var(--color-primary) 10%,
      var(--color-base-100)
    );
    color: var(--color-primary);
  }

  .user-message .message-bubble {
    background: var(--color-primary);
    color: var(--color-primary-content);
  }

  .message-row:not(.user-message) .message-bubble {
    border: 1px solid var(--color-base-300);
    background: var(--color-base-100);
    color: var(--color-base-content);
  }

  .suggestion-row {
    color: var(--color-base-content);
  }

  .composer :global(.send-button) {
    background: var(--color-primary);
    color: var(--color-primary-content);
  }

  .composer :global(.send-button:hover:not(:disabled)) {
    background: color-mix(
      in oklab,
      var(--color-primary) 88%,
      var(--color-base-100)
    );
  }

  .typing-dot {
    width: 4px;
    height: 4px;
    border-radius: 50%;
    background: color-mix(in oklab, var(--color-base-content) 62%, transparent);
    animation: pulse 900ms ease-in-out infinite alternate;
  }

  .delay-one {
    animation-delay: 180ms;
  }
  .delay-two {
    animation-delay: 360ms;
  }

  @keyframes pulse {
    from {
      opacity: 0.35;
      transform: translateY(1px);
    }
    to {
      opacity: 1;
      transform: translateY(-1px);
    }
  }

  @keyframes chat-enter {
    from {
      opacity: 0;
      transform: translateY(0.5rem) scale(0.985);
    }
    to {
      opacity: 1;
      transform: translateY(0) scale(1);
    }
  }

  @media (max-width: 480px) {
    .assistant-dock {
      right: 0.75rem;
      bottom: 0.75rem;
    }

    .assistant-panel {
      width: calc(100vw - 1.5rem);
      height: min(640px, calc(100dvh - 5.5rem));
      min-height: min(360px, calc(100dvh - 5.5rem));
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .typing-dot,
    .assistant-panel {
      animation: none;
    }
  }
</style>
