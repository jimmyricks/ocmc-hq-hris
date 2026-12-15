<script lang="ts">
  import * as Field from "$lib/components/ui/field/index.js";

  interface Props {
    /** Error bag from createFormErrors() (or any record of field → message). */
    errors: Record<string, string>;
    /** Field key to render the error for. */
    field: string;
    /** Optional id so the control can reference it with aria-describedby. */
    id?: string;
  }

  let { errors, field, id = undefined }: Props = $props();
</script>

{#if errors[field]}
  <Field.Error {id}>{errors[field]}</Field.Error>
{/if}
