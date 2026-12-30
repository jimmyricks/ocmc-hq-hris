<script lang="ts">
  import { Input } from "$lib/components/ui/input/index.js";
  import DatePicker from "./date-picker.svelte";

  interface Props {
    id: string;
    label: string;
    value?: string;
    defaultTime?: string;
    step?: number | string;
    onValueChange?: (value: string) => void;
  }

  let {
    id,
    label,
    value = $bindable(""),
    defaultTime = "09:00",
    step,
    onValueChange,
  }: Props = $props();

  let dateValue = $derived(value.slice(0, 10));
  let timeValue = $derived(value.slice(11));

  function handleDateChange(date: string) {
    const time = timeValue || defaultTime;
    value = date ? `${date}T${time}` : "";
    onValueChange?.(value);
  }

  function handleTimeInput(event: Event) {
    if (!dateValue) return;
    const time = (event.currentTarget as HTMLInputElement).value || defaultTime;
    value = `${dateValue}T${time}`;
    onValueChange?.(value);
  }
</script>

<div class="grid grid-cols-[minmax(0,1fr)_8rem] gap-2">
  <DatePicker
    id={`${id}-date`}
    label={label}
    value={dateValue}
    onValueChange={handleDateChange}
  />
  <div>
    <label class="sr-only" for={`${id}-time`}>{label} time</label>
    <Input
      id={`${id}-time`}
      type="time"
      class="text-sm"
      value={timeValue || (dateValue ? defaultTime : "")}
      disabled={!dateValue}
      {step}
      oninput={handleTimeInput}
    />
  </div>
</div>
