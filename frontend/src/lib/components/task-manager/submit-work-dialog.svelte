<script lang="ts">
  import { untrack } from "svelte";
  import { defaults, superForm } from "sveltekit-superforms/client";
  import { zod4Client } from "sveltekit-superforms/adapters";
  import { taskSubmissionSchema } from "$lib/schemas/task-submission";
  import * as Dialog from "$lib/components/ui/dialog/index.js";
  import SendIcon from "@lucide/svelte/icons/send";
  import type { SubmissionMode } from "$lib/task-manager/types.js";

  interface Props {
    open?: boolean;
    taskTitle: string;
    submissionMode?: SubmissionMode;
    externalLink: string;
    content: string;
    notes: string;
    submitting: boolean;
    formId?: string;
    onSubmit: () => void;
  }

  let {
    open = $bindable(false),
    taskTitle,
    submissionMode = "link",
    externalLink = $bindable(""),
    content = $bindable(""),
    notes = $bindable(""),
    submitting,
    formId = "submit-work-form",
    onSubmit,
  }: Props = $props();

  const submissionAdapter = zod4Client(taskSubmissionSchema);
  const submissionFormId = untrack(() => formId);
  const submissionForm = superForm(
    defaults(
      { submissionMode: "link" as const, externalLink: "", content: "", notes: "" },
      submissionAdapter,
    ),
    {
    SPA: true,
    id: submissionFormId,
    validators: submissionAdapter,
    validationMethod: "onsubmit",
    onUpdate: async ({ form }) => {
      if (!form.valid) return;
      externalLink = form.data.externalLink;
      content = form.data.content;
      notes = form.data.notes;
      onSubmit();
    },
    },
  );
  const form = submissionForm.form;
  const errors = submissionForm.errors;
  const enhance = submissionForm.enhance;
  function fieldErrors(value: unknown): { message: string }[] {
    return Array.isArray(value)
      ? value.filter((message): message is string => typeof message === "string").map((message) => ({ message }))
      : [];
  }

  $effect(() => {
    form.update((values) => ({
      ...values,
      submissionMode,
      externalLink,
      content,
      notes,
    }));
  });
</script>

<Dialog.Root bind:open>
  <Dialog.Content class="max-w-lg">
    <Dialog.Header>
      <Dialog.Title>Submit Work</Dialog.Title>
      <Dialog.Description>
        Submitting "{taskTitle}" sends it for review.
      </Dialog.Description>
    </Dialog.Header>
    <form method="POST" use:enhance>
      <div class="flex min-w-0 flex-col gap-4">
      {#if submissionMode === "text"}
        <div class="fieldset min-w-0">
          <label class="label font-semibold text-base-content" for="submission-content"
            >Content *</label
          >
          <textarea
            id="submission-content"
            name="content"
            class="textarea border-base-300 w-full textarea-sm min-h-[160px]"
            bind:value={$form.content}
            placeholder="Paste the completed text (e.g. article, caption)"
          ></textarea>
          {#each fieldErrors($errors.content) as error (error.message)}
            <p class="m-0 text-xs text-error">{error.message}</p>
          {/each}
        </div>
      {:else}
        <div class="fieldset min-w-0">
          <label class="label font-semibold text-base-content" for="external-link"
            >External Link *</label
          >
          <input
            id="external-link"
            name="externalLink"
            type="url"
            class="input border-base-300 w-full input-sm"
            bind:value={$form.externalLink}
            placeholder="https://drive.google.com/..."
          />
          {#each fieldErrors($errors.externalLink) as error (error.message)}
            <p class="m-0 text-xs text-error">{error.message}</p>
          {/each}
        </div>
      {/if}
      <div class="fieldset min-w-0">
        <label class="label font-semibold text-base-content" for="submit-notes"
          >Notes</label
        >
        <textarea
          id="submit-notes"
          name="notes"
          class="textarea border-base-300 w-full textarea-sm min-h-[100px]"
          bind:value={$form.notes}
          placeholder="Describe what was completed"
        ></textarea>
      </div>
      </div>
      <Dialog.Footer>
      <button type="button" onclick={() => (open = false)} class="btn btn-outline border-base-300 btn-sm">
        Cancel
      </button>
      <button
        type="submit"
        disabled={submitting}
        class="btn btn-primary btn-sm gap-1.5"
      >
        <SendIcon class="size-4" />
        {submitting ? "Submitting..." : "Submit for Review"}
      </button>
      </Dialog.Footer>
    </form>
  </Dialog.Content>
</Dialog.Root>
