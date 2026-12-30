<script lang="ts">
  import * as Card from "$lib/components/ui/card/index.js";
  import * as Tabs from "$lib/components/ui/tabs/index.js";
  import { Spinner } from "$lib/components/ui/spinner/index.js";
    import ResponsiveDialog from "$lib/components/responsive-dialog.svelte";
  import { dialogParts } from "$lib/components/responsive-dialog-parts.svelte.js";
  import * as Empty from "$lib/components/ui/empty/index.js";
  import * as Item from "$lib/components/ui/item/index.js";
  import * as Alert from "$lib/components/ui/alert/index.js";
  import * as Avatar from "$lib/components/ui/avatar/index.js";
  import { Skeleton } from "$lib/components/ui/skeleton/index.js";
  import { Badge } from "$lib/components/ui/badge/index.js";
  import { Button } from "$lib/components/ui/button/index.js";
  import { Progress } from "$lib/components/ui/progress/index.js";
  import { onMount, type Component } from "svelte";
  import { goto } from "$app/navigation";
  import { attendanceApi } from "$lib/attendance/api";
  import {
    formatAttendanceDateTime,
  } from "$lib/attendance/format";
  import type { AttendanceRecord } from "$lib/attendance/types";
  import { getToken } from "$lib/auth";
  import { toast } from "svelte-sonner";
  import { useAppState } from "$lib/app-state.svelte.js";
  import { subscribeEntityInvalidation } from "$lib/entity-sync.js";
  import { avatarUrlForUser } from "$lib/user-avatar-cache.svelte.js";
  import TaskDetailModal from "$lib/components/task-manager/task-detail-modal.svelte";
  import ProjectTaskCards from "$lib/components/task-manager/project-task-cards.svelte";
  import OnboardingCard from "$lib/components/onboarding-card.svelte";
  import { listAllProjects } from "$lib/api/project-tasks";
  import { createQuery } from "@tanstack/svelte-query";
  import { browser } from "$app/environment";
  import { getDashboardAttention } from "$lib/api/dashboard";
  import type { DashboardAttention } from "$lib/api/dashboard";
  import type { components } from "$lib/api/schema";
  import type { BadgeVariant } from "$lib/components/ui/badge/index.js";
  import { payrollApi } from "$lib/payroll/api.js";
  import type { Task } from "$lib/task-manager/types.js";
  import type { PayrollSetupStatus } from "$lib/payroll/types.js";
  import {
    PRIORITY_META,
    formatDueDate,
    priorityOf,
    stateBadge,
  } from "$lib/task-manager/utils.js";
  import { projectIcon } from "$lib/task-manager/project-icons.js";
  import FloatingTabBar, { type FloatingTabItem } from "$lib/components/floating-tab-bar.svelte";

  import AlarmClockIcon from "@lucide/svelte/icons/alarm-clock";
  import ClockIcon from "phosphor-svelte/lib/ClockIcon";
  import EyeIcon from "phosphor-svelte/lib/EyeIcon";
  import FolderIcon from "phosphor-svelte/lib/FolderIcon";
  import UserCheckIcon from "phosphor-svelte/lib/UserCheckIcon";
  import ArrowUpRightIcon from "@lucide/svelte/icons/arrow-up-right";
  import CalendarClockIcon from "@lucide/svelte/icons/calendar-clock";
  import ChartBarIcon from "@lucide/svelte/icons/chart-bar";
  import CheckCircle2Icon from "@lucide/svelte/icons/check-circle-2";
  import ClipboardListIcon from "@lucide/svelte/icons/clipboard-list";
  import InboxIcon from "@lucide/svelte/icons/inbox";
  import UsersIcon from "@lucide/svelte/icons/users";
  import WalletIcon from "@lucide/svelte/icons/wallet";
  import ZapIcon from "@lucide/svelte/icons/zap";
  import LogInIcon from "@lucide/svelte/icons/log-in";
  import LogOutIcon from "@lucide/svelte/icons/log-out";

  type ProjectListItem = components["schemas"]["ProjectListItem"];
  type AttentionTaskItem = DashboardAttention["task_items"][number];

  let detailOpen = $state(false);
  let detailTaskId = $state<string | null>(null);
  let loadError = $state("");
  let attendanceRecords = $state<AttendanceRecord[]>([]);
  let payrollSetup = $derived(payrollSetupQuery.data ?? null);
  let attendanceLoading = $state(true);
  let attendanceSaving = $state(false);
  let timeDialogOpen = $state(false);
  let now = $state(new Date());
  type MobileSection = "facts" | "tasks" | "actions";
  let mobileSection = $state<MobileSection>("tasks");
  const mobileSections: FloatingTabItem<MobileSection>[] = [
    { key: "facts", label: "Fast facts", icon: ChartBarIcon },
    { key: "tasks", label: "Urgent tasks", icon: AlarmClockIcon },
    { key: "actions", label: "Actions", icon: ZapIcon },
  ];
  const appState = useAppState();
  const regularAttendance = $derived(
    attendanceRecords.find((record) => record.kind === "regular"),
  );
  const openAttendanceRecord = $derived(
    attendanceRecords.find((record) => record.status === "open"),
  );
  const clockedIn = $derived(openAttendanceRecord?.kind === "regular");
  const dayComplete = $derived(
    Boolean(regularAttendance?.ended_at) && !clockedIn,
  );
  const punchDirection = $derived<"time-in" | "time-out" | null>(
    clockedIn ? "time-out" : regularAttendance ? null : "time-in",
  );

  let canManagePayProfiles = $derived(
    Boolean(appState.workspaceContext?.capabilities?.can_manage_pay_profiles),
  );

  const projectsQuery = createQuery(() => ({
    queryKey: ["projects", "list", appState.user?.id ?? "anonymous"],
    queryFn: () => listAllProjects(),
    enabled: browser && Boolean(appState.user?.id) && appState.can("project", "can_read"),
  }));
  const attentionQuery = createQuery(() => ({
    queryKey: ["dashboard", "attention", appState.user?.id ?? "anonymous"],
    queryFn: () => getDashboardAttention(50),
    enabled: browser && Boolean(appState.user?.id),
  }));
  const payrollSetupQuery = createQuery(() => ({
    queryKey: ["payroll", "setup", appState.user?.id ?? "anonymous"],
    queryFn: () => payrollApi.getSetupStatus(),
    enabled: browser && Boolean(appState.user?.id) && canManagePayProfiles,
  }));
  let projects = $derived(projectsQuery.data ?? []);
  let attention = $derived(attentionQuery.data ?? null);
  let loading = $derived(
    projectsQuery.isPending || attentionQuery.isPending,
  );

  type OnboardingStep = {
    key: string;
    label: string;
    done: boolean;
    detail?: string;
  };

  type OnboardingSetup = {
    key: string;
    title: string;
    description: string;
    steps: OnboardingStep[];
    href: string;
    actionLabel: string;
  };

  function countText(count: number, singular: string, plural: string) {
    return `${count} ${count === 1 ? singular : plural}`;
  }

  function gapDetail(
    count: number,
    singular: string,
    plural: string,
    suffix: string,
  ) {
    return count === 0
      ? undefined
      : `${countText(count, singular, plural)} ${suffix}`;
  }

  let onboardingSetups = $derived.by((): OnboardingSetup[] => {
    const user = appState.user;
    const setups: OnboardingSetup[] = user
      ? [
          {
            key: "profile",
            title: "Complete your profile",
            description:
              "A few details help your teammates recognize you and reach you.",
            steps: [
              {
                key: "photo",
                label: "Add a profile photo",
                done: Boolean(user.avatar_url),
              },
              {
                key: "nickname",
                label: "Add a nickname",
                done: Boolean(user.nickname?.trim()),
              },
              {
                key: "contact",
                label: "Add your contact number",
                done: Boolean(user.contact_number?.trim()),
              },
            ],
            href: "/profile",
            actionLabel: "Go to your profile",
          },
        ]
      : [];

    if (!canManagePayProfiles || !payrollSetup) return setups;
    const employeeAction = { href: "/employees", actionLabel: "Open employees" };
    return [
      ...setups,
      {
        key: "task-types",
        title: "Create task types",
        description:
          "Task types are required before employees can be assigned work.",
        steps: [
          {
            key: "catalog",
            label: "Add at least one active task type",
            done: payrollSetup.task_type_count > 0,
          },
        ],
        href: "/task-types",
        actionLabel: "Open task types",
      },
      {
        key: "pay-type",
        title: "Set employee pay types",
        description: "Monthly, task-based, or both can apply to each employee.",
        steps: [
          {
            key: "pay-type",
            label: "Choose a pay type for every active employee",
            done: payrollSetup.missing_pay_type_count === 0,
            detail: gapDetail(
              payrollSetup.missing_pay_type_count,
              "employee is",
              "employees are",
              "missing a monthly or task-based pay type.",
            ),
          },
        ],
        ...employeeAction,
      },
      {
        key: "monthly-base",
        title: "Add monthly base rates",
        description:
          "Monthly payroll needs a positive base rate for each monthly employee.",
        steps: [
          {
            key: "monthly-base",
            label: "Set a base rate for every monthly employee",
            done: payrollSetup.missing_monthly_base_rate_count === 0,
            detail: gapDetail(
              payrollSetup.missing_monthly_base_rate_count,
              "monthly employee is",
              "monthly employees are",
              "missing a base rate.",
            ),
          },
        ],
        ...employeeAction,
      },
      {
        key: "task-rates",
        title: "Assign employee tasks and rates",
        description:
          "Task-based employees need an assigned task type with a positive rate.",
        steps: [
          {
            key: "task-rates",
            label: "Assign a task type and rate to every task-based employee",
            done: payrollSetup.missing_task_rate_count === 0,
            detail: gapDetail(
              payrollSetup.missing_task_rate_count,
              "task-based employee has",
              "task-based employees have",
              "no assigned task type with a rate.",
            ),
          },
        ],
        ...employeeAction,
      },
    ];
  });
  let incompleteOnboardingSetups = $derived(
    onboardingSetups.filter((setup) => setup.steps.some((step) => !step.done)),
  );
  let showOnboarding = $derived(incompleteOnboardingSetups.length > 0);
  let activeProjects = $derived(
    projects.filter((project) => project.status !== "closed"),
  );

  const attentionActionLabels: Record<string, string> = {
    task_reviews: "Review task submissions",
    assigned_tasks: "View assigned tasks",
    payroll_runs: "Review payroll runs",
    payroll_task_inclusions: "Review payroll tasks",
    payroll_ready_tasks: "Prepare payroll tasks",
    attendance_records: "Review attendance records",
    attendance_corrections: "Review attendance corrections",
  };

  let attentionItems = $derived(attention?.task_items ?? []);
  let attentionQueues = $derived(attention?.queues ?? []);
  let hrAttentionQueues = $derived(
    attentionQueues.filter(
      (queue) =>
        queue.count > 0 && queue.kind === "hr",
    ),
  );
  let attentionCount = $derived(attention?.total_count ?? 0);
  let attentionActionHref = $derived(attention?.action_href ?? null);
  let attentionActionLabel = $derived(
    attention?.action_queue_key
      ? (attentionActionLabels[attention.action_queue_key] ??
          "Open needs attention")
      : "Open needs attention",
  );
  let hasAttentionItems = $derived(
    attentionItems.length > 0 || hrAttentionQueues.length > 0,
  );

  let projectCards = $derived(
    activeProjects.map((project) => {
      const taskCounts = project.task_counts;
      const total = taskCounts?.total ?? 0;
      const completed = taskCounts?.completed ?? 0;
      const members = project.members ?? [];
      return {
        project,
        total,
        members,
        visibleMembers: members.slice(0, 4),
        extraMemberCount: Math.max(0, members.length - 4),
        progress: total ? Math.round((completed / total) * 100) : 0,
      };
    }),
  );

  let urgentTaskItems = $derived.by(() => {
    const seen = new Set<string>();
    return attentionItems.filter((item) => {
      if (seen.has(item.task.id)) return false;
      seen.add(item.task.id);
      return true;
    });
  });

  function attentionItemBadge(item: AttentionTaskItem): {
    label: string;
    badgeVariant: BadgeVariant;
  } | null {
    if (item.reason === "revision") {
      return { label: "Revision requested", badgeVariant: "destructive" };
    }
    if (item.reason === "overdue") {
      return { label: "Overdue", badgeVariant: "destructive" };
    }
    if (item.reason === "due_soon") {
      return null;
    }
    return stateBadge(item.task);
  }

  function solidBadgeVariant(variant: BadgeVariant): BadgeVariant {
    switch (variant) {
      case "destructive":
        return "destructiveSolid";
      case "success":
        return "successSolid";
      case "warning":
        return "warningSolid";
      case "info":
        return "infoSolid";
      case "soft":
        return "softSolid";
      default:
        return variant;
    }
  }

  function taskAssigneeAvatar(task: Task) {
    return task.assignee_avatar_url ?? avatarUrlForUser(task.assignee_user_id);
  }

  function taskAssigneeSeed(task: Task): string {
    return task.assignee_user_id ?? task.assignee_name ?? "unassigned";
  }

  let dateLabel = $derived(
    new Intl.DateTimeFormat("en-US", {
      weekday: "long",
      month: "long",
      day: "numeric",
    }).format(new Date()),
  );
  let timeLabel = $derived(
    new Intl.DateTimeFormat("en-US", {
      hour: "numeric",
      minute: "2-digit",
    }).format(now),
  );

  type QuickLink = {
    href: string;
    title: string;
    description: string;
    icon: Component;
  };

  let dashboardUser = $derived(appState.user);
  let isSupervisorUser = $derived(
    Boolean(
      dashboardUser?.is_superuser ||
        dashboardUser?.roles.some((role) =>
          ["administrator", "project_manager"].includes(role),
        ),
    ),
  );
  let fastFactStats = $derived.by(() => {
    const queueCount = (key: string) =>
      attentionQueues.find((queue) => queue.key === key)?.count ?? 0;
    const stats: Array<{ label: string; value: number; icon: Component; color: string }> = [];
    if (isSupervisorUser) {
      stats.push({ label: "Reviews", value: queueCount("task_reviews"), icon: EyeIcon, color: "var(--info)" });
    }
    stats.push({ label: "Assigned", value: queueCount("assigned_tasks"), icon: UserCheckIcon, color: "var(--success)" });
    stats.push({ label: "Projects", value: activeProjects.length, icon: FolderIcon, color: "var(--primary)" });
    return stats;
  });
  let displayName = $derived(
    dashboardUser?.nickname?.trim() ||
      dashboardUser?.full_name?.trim().split(/\s+/)[0] ||
      "there",
  );
  let attendanceStatus = $derived.by(() => {
    if (clockedIn && regularAttendance?.started_at) {
      return `Timed in at ${formatAttendanceDateTime(
        regularAttendance.started_at,
        regularAttendance.timezone,
      )}`;
    }
    if (dayComplete) return "Finished for today";
    return "Not timed in yet";
  });
  let quickLinks = $derived.by((): QuickLink[] => {
    const links: QuickLink[] = [];
    if (appState.can("task", "can_read")) {
      links.push({
        href: "/project/all?states=to_do&states=in_progress",
        title: "My active work",
        description: "Open assigned tasks",
        icon: ClipboardListIcon,
      });
      if (isSupervisorUser) {
        links.push({
          href: "/project/all?states=for_review",
          title: "Review queue",
          description: "Check submitted work",
          icon: InboxIcon,
        });
      }
    }
    links.push({
      href: "/attendance",
      title: "DTR / Logs",
      description: "Review your attendance",
      icon: CalendarClockIcon,
    });
    if (canManagePayProfiles) {
      links.push(
        {
          href: "/payroll",
          title: "Payroll",
          description: "Review periods and runs",
          icon: WalletIcon,
        },
        {
          href: "/employees",
          title: "Employees",
          description: "Maintain people and rates",
          icon: UsersIcon,
        },
      );
    }
    return links;
  });

  function userInitials(name: string | null | undefined) {
    const initials = (name ?? "")
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((part) => part[0]?.toUpperCase())
      .join("");
    return initials || "OC";
  }

  function projectName(task: Task) {
    return (
      task.project_name ??
      projects.find((project) => project.id === task.project_id)?.name ??
      "Unassigned project"
    );
  }

  function openTask(task: Task) {
    detailTaskId = task.id;
    detailOpen = true;
  }

  async function loadAttendance() {
    attendanceLoading = true;
    try {
      attendanceRecords = (await attendanceApi.getToday()).records;
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "DTR could not load.",
      );
    } finally {
      attendanceLoading = false;
    }
  }

  async function punchAttendance(direction: "time-in" | "time-out") {
    if (attendanceSaving) return false;
    attendanceSaving = true;
    try {
      await attendanceApi.punch(direction);
      toast.success(
        direction === "time-in"
          ? "Time-in recorded."
          : "Time-out recorded and sent to HR.",
      );
      await loadAttendance();
      return true;
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "DTR could not be saved.",
      );
      return false;
    } finally {
      attendanceSaving = false;
    }
  }

  async function confirmPunch() {
    if (!punchDirection) return;
    const ok = await punchAttendance(punchDirection);
    if (ok) timeDialogOpen = false;
  }

  onMount(() => {
    if (!getToken()) {
      goto("/login");
      return;
    }
    void loadAttendance();
    const clock = setInterval(() => (now = new Date()), 15_000);
    const stopInvalidation = subscribeEntityInvalidation(
      (entity) => entity.startsWith("attendance") || entity === "time_punch",
      () => {
        void loadAttendance();
      },
      600,
    );
    return () => {
      clearInterval(clock);
      stopInvalidation();
    };
  });

  const Ui = $derived(dialogParts());
</script>

<svelte:head>
  <title>Overview · OCMC HQ</title>
  <meta
    name="description"
    content="Your operations hub: tasks, projects, approvals and payroll at a glance."
  />
</svelte:head>

<div class="dashboard flex flex-col gap-6 sm:gap-7" data-mobile-section={mobileSection}>
  <section class="dashboard-hero" data-layout-label="Hero" data-label-placement="center" aria-labelledby="dashboard-title">
    <div class="hero-identity" data-layout-label="Hero identity">
      <Avatar.Root size="lg">
        {#if dashboardUser?.avatar_url}
          <Avatar.Image src={dashboardUser.avatar_url} alt="" />
        {/if}
        <Avatar.Fallback seed={dashboardUser?.id}>
          {userInitials(dashboardUser?.full_name)}
        </Avatar.Fallback>
      </Avatar.Root>
      <div class="min-w-0">
        <h1 id="dashboard-title" class="hero-title">Hi, {displayName}!</h1>
      </div>
    </div>
    <div class="hero-time" data-layout-label="Local time">
      <span>Local time</span>
      <strong>{timeLabel}</strong>
    </div>
  </section>

  <div class="dashboard-columns">
    <aside
      class="dashboard-column left-column"
      data-layout-label="Left rail"
      data-label-placement="center"
      aria-label="Fast facts and setup"
    >
      <div class="rail-scroll scroll-fade">
        <div class="rail-block fast-facts" data-layout-label="Fast facts section" data-label-placement="center">
          <div class="rail-heading">
            <h2>Fast facts</h2>
            <p>Current work and project counts.</p>
          </div>
          {#if loading}
            <Skeleton class="h-28 w-full rounded-2xl" aria-hidden="true" />
          {:else}
            <dl class="focus-stats" data-layout-label="Focus stats">
              <div style:--stat-color="var(--warning)">
                <span class="focus-stat-icon" aria-hidden="true">
                  <ClockIcon weight="fill" color="var(--warning)" />
                </span>
                <dd>{attentionCount}</dd>
                <dt>Waiting</dt>
              </div>
              {#each fastFactStats as stat (stat.label)}
                {@const StatIcon = stat.icon}
                <div style:--stat-color={stat.color}>
                  <span class="focus-stat-icon" aria-hidden="true">
                    <StatIcon weight="fill" color={stat.color} />
                  </span>
                  <dd>{stat.value}</dd>
                  <dt>{stat.label}</dt>
                </div>
              {/each}
            </dl>
          {/if}
        </div>

  {#if showOnboarding}
    <section class="setup-strip" data-layout-label="Setup strip" data-label-placement="center" aria-labelledby="setup-title">
      <div class="section-heading">
        <div>
          <h2 id="setup-title">Finish setting up</h2>
          <p>Complete these workspace basics once, then the cards disappear.</p>
        </div>
        <Badge variant="secondary">
          {incompleteOnboardingSetups.length}
          {incompleteOnboardingSetups.length === 1 ? "remaining" : "remaining"}
        </Badge>
      </div>
      <div class="setup-grid">
        {#each incompleteOnboardingSetups as setup (setup.key)}
          <div data-layout-label={"Setup card: " + setup.title} data-label-placement="center">
            <OnboardingCard {setup} />
          </div>
        {/each}
      </div>
    </section>
  {/if}
      </div>
    </aside>

    <section
      class="dashboard-column center-column"
      data-layout-label="Center feed"
      data-label-placement="center"
      aria-label="Tasks and projects"
    >
      <section class="work-feed min-w-0" data-layout-label="Center work area" data-label-placement="center" aria-label="Tasks and projects">
        <Tabs.Root value="tasks" class="work-tabs">
          <div class="feed-tabbar" data-layout-label="Tab bar" data-label-placement="center">
            <Tabs.List class="work-tab-list" aria-label="Task and project views">
              <Tabs.Trigger value="tasks">
                <ClipboardListIcon />
                Tasks
              </Tabs.Trigger>
              <Tabs.Trigger value="projects">
                <UsersIcon />
                Projects
              </Tabs.Trigger>
            </Tabs.List>
            {#if attentionActionHref}
              <Button variant="secondary" size="sm" href={attentionActionHref}>
                {attentionActionLabel}
                <ArrowUpRightIcon data-icon="inline-end" />
              </Button>
            {/if}
          </div>

          <div class="feed-scroll scroll-fade" data-layout-label="Scrollable content" data-label-placement="center">
            {#if loadError}
              <Alert.Root variant="destructive">
                {loadError}
              </Alert.Root>
            {/if}

          <Tabs.Content value="tasks" class="feed-panel">
            {#if loading}
              <div class="feed-card-list" data-layout-label="Urgent task cards" data-label-placement="center">
                {#each Array.from({ length: 3 }) as _, i (i)}
                  <Skeleton class="h-48 w-full rounded-3xl" aria-hidden="true"></Skeleton>
                {/each}
              </div>
            {:else}
              {#if hrAttentionQueues.length > 0}
                <div class="queue-strip" data-layout-label="HR action queues" data-label-placement="center">
                  <div class="feed-subheading">
                    <h3>Operations queues</h3>
                    <p>Payroll and attendance items need action.</p>
                  </div>
                  <div class="queue-grid">
                    {#each hrAttentionQueues as queue (queue.key)}
                      {@const QueueIcon = queue.key.startsWith("attendance")
                        ? CalendarClockIcon
                        : WalletIcon}
                      <a class="queue-card" href={queue.href} style:--stat-color="var(--warning)">
                        <span class="focus-stat-icon" aria-hidden="true">
                          <QueueIcon weight="fill" color="var(--warning)" />
                        </span>
                        <strong class="queue-count">{queue.count}</strong>
                        <span class="queue-label">{queue.key === "attendance_records" ? "Attendance to review" : queue.label}</span>
                      </a>
                    {/each}
                  </div>
                </div>
              {/if}

              {#if urgentTaskItems.length === 0}
                <Empty.Root class="feed-empty">
                  <Empty.Header>
                    <Empty.Media variant="icon">
                      <CheckCircle2Icon aria-hidden="true" />
                    </Empty.Media>
                    <Empty.Title>No urgent tasks</Empty.Title>
                    <Empty.Description>
                      Assigned work, reviews, revisions, and deadlines will appear here.
                    </Empty.Description>
                  </Empty.Header>
                </Empty.Root>
              {:else}
                <div class="feed-card-list" data-layout-label="Urgent task cards" data-label-placement="center">
                  <ProjectTaskCards
                    tasks={urgentTaskItems.slice(0, 6).map((item) => item.task)}
                    loading={false}
                    showProject
                    canApprove={false}
                    onOpen={openTask}
                    onChanged={() => void attentionQuery.refetch()}
                  />
                  {#if urgentTaskItems.length > 6}
                    <div class="flex justify-center pt-1">
                      <Button
                        variant="outline"
                        size="sm"
                        href={attentionActionHref ?? "/project/all?states=to_do&states=in_progress&states=for_review"}
                      >
                        View all {attentionCount} tasks
                        <ArrowUpRightIcon data-icon="inline-end" />
                      </Button>
                    </div>
                  {/if}
                </div>
              {/if}
            {/if}
          </Tabs.Content>

          <Tabs.Content value="projects" class="feed-panel">
            {#if loading}
              <div class="feed-card-list" data-layout-label="Project cards" data-label-placement="center">
                {#each Array.from({ length: 3 }) as _, i (i)}
                  <Skeleton class="h-52 w-full rounded-3xl" aria-hidden="true"></Skeleton>
                {/each}
              </div>
            {:else if projectCards.length === 0}
              <Empty.Root class="feed-empty">
                <Empty.Header>
                  <Empty.Title>No active projects yet</Empty.Title>
                  <Empty.Description>
                    Active projects visible to you will appear here.
                  </Empty.Description>
                </Empty.Header>
              </Empty.Root>
            {:else}
              <div class="feed-card-list project-card-list" data-layout-label="Project cards" data-label-placement="center">
                {#each projectCards as entry (entry.project.id)}
                  {@const project = entry.project}
                  {@const ProjectIcon = projectIcon(project.icon)}
                  <article
                    class="relative grid overflow-hidden rounded-[1.25rem] p-1.5 transition-transform hover:-translate-y-0.5 focus-within:outline-2 focus-within:outline-offset-3 focus-within:outline-ring"
                    style:background-color={project.color ?? "var(--primary)"}
                  >
                    <div class="grid gap-3 rounded-[1rem] bg-card p-3">
                      <header class="flex min-w-0 items-center gap-2">
                        <ProjectIcon
                          weight="fill"
                          class="size-5 shrink-0"
                          color={project.color ?? "var(--primary)"}
                          aria-hidden="true"
                        />
                        <h3 class="m-0 min-w-0 text-base leading-snug font-normal">
                          <a class="card-link" href="/project/{project.id}">
                            {project.name ?? "Untitled project"}
                          </a>
                        </h3>
                      </header>

                      <div class="grid gap-1.5">
                        <div class="flex items-center justify-between gap-4 text-sm text-muted-foreground">
                          <span>Completion</span>
                          <strong class="font-semibold text-foreground">{entry.progress}%</strong>
                        </div>
                        <Progress
                          value={entry.progress}
                          class="h-2 w-full"
                          aria-label={(project.name ?? "Untitled project") + " completion"}
                        />
                      </div>

                      <footer class="flex items-center justify-between gap-2 border-t border-border pt-3">
                        {#if entry.members.length > 0}
                          <div class="flex min-w-0 items-center gap-2">
                            <Avatar.Group aria-label={countText(entry.members.length, "member", "members")}>
                              {#each entry.visibleMembers as member (member.user_id)}
                                <Avatar.Root size="sm">
                                  {#if member.avatar_url}
                                    <Avatar.Image src={member.avatar_url} alt="" />
                                  {/if}
                                  <Avatar.Fallback seed={member.user_id}>
                                    {userInitials(member.name)}
                                  </Avatar.Fallback>
                                  <span class="sr-only">{member.name}</span>
                                </Avatar.Root>
                              {/each}
                              {#if entry.extraMemberCount > 0}
                                <Avatar.GroupCount>+{entry.extraMemberCount}</Avatar.GroupCount>
                              {/if}
                            </Avatar.Group>
                            <span class="truncate text-sm text-muted-foreground">{countText(entry.members.length, "member", "members")}</span>
                          </div>
                        {:else}
                          <div class="no-members">
                            <UsersIcon aria-hidden="true" />
                            <span>No members yet</span>
                          </div>
                        {/if}
                        {#if project.status}
                          <Badge variant={project.status === "active" ? "successSolid" : "muted"}>
                            {project.status}
                          </Badge>
                        {/if}
                      </footer>
                    </div>
                  </article>
                {/each}
              </div>
            {/if}
          </Tabs.Content>
          </div>
        </Tabs.Root>
      </section>
    </section>

    <aside
      class="dashboard-column right-column"
      data-layout-label="Right rail"
      data-label-placement="center"
      aria-label="Actions and shortcuts"
    >
      <div class="rail-scroll scroll-fade">
      <div data-layout-label="Attendance action card" data-label-placement="center">
          <Card.Root size="sm">
            <Card.Header>
              <Card.Title>Attendance</Card.Title>
              <Card.Description>{attendanceStatus}</Card.Description>
            </Card.Header>
            <Card.Content>
              {#if attendanceLoading}
                <Skeleton class="h-11 w-full rounded-xl" aria-hidden="true" />
              {:else if punchDirection}
                <Button
                  type="button"
                  class="w-full"
                  variant={clockedIn ? "secondary" : "default"}
                  disabled={attendanceSaving || dayComplete}
                  onclick={() => (timeDialogOpen = true)}
                >
                  {#if clockedIn}
                    <LogOutIcon data-icon="inline-start" />
                    Time Out
                  {:else}
                    <LogInIcon data-icon="inline-start" />
                    Time In
                  {/if}
                </Button>
              {:else if dayComplete}
                <Badge variant="secondary" class="w-fit">
                  <CheckCircle2Icon />
                  Timed out for today
                </Badge>
              {/if}
            </Card.Content>
          </Card.Root>
        </div>

        <div class="rail-block jump-back" data-layout-label="Jump back in section" data-label-placement="center">
          <div class="rail-heading">
            <h2>Jump back in</h2>
            <p>Shortcuts to the work you use most.</p>
          </div>
          <Item.Group class="gap-2">
            {#each quickLinks as quick (quick.title)}
              {@const QuickIcon = quick.icon}
              <Item.Root variant="muted" size="sm" role="listitem">
                {#snippet child({ props })}
                  <a href={quick.href} {...props}>
                    <Item.Media variant="icon">
                      <QuickIcon aria-hidden="true" />
                    </Item.Media>
                    <Item.Content class="min-w-0 gap-0.5">
                      <Item.Title>{quick.title}</Item.Title>
                      <Item.Description>{quick.description}</Item.Description>
                    </Item.Content>
                    <Item.Actions class="ml-auto shrink-0">
                      <ArrowUpRightIcon aria-hidden="true" />
                    </Item.Actions>
                  </a>
                {/snippet}
              </Item.Root>
            {/each}
          </Item.Group>
        </div>
      </div>
    </aside>
  </div>
</div>

<FloatingTabBar items={mobileSections} bind:value={mobileSection} label="Dashboard sections" />

<ResponsiveDialog bind:open={timeDialogOpen} class="sm:max-w-sm">
  {#snippet body()}
    <Ui.Header>
      <Ui.Title>
        {punchDirection === "time-out" ? "Time out" : "Time in"}
      </Ui.Title>
      <Ui.Description class="max-[49.999rem]:hidden">
        {dateLabel} · {timeLabel}
      </Ui.Description>
    </Ui.Header>
    <div class="flex flex-col items-center gap-1 py-2 text-center">
      <span class="text-4xl font-bold tabular-nums tracking-tight">{timeLabel}</span>
      <span class="text-sm text-foreground/60">{dateLabel}</span>
      {#if regularAttendance}
        <span class="mt-2 text-sm text-foreground/60">
          Time-in was recorded at
          {formatAttendanceDateTime(
            regularAttendance.started_at,
            regularAttendance.timezone,
          )}
        </span>
      {/if}
    </div>
    {/snippet}

    {#snippet footer()}
    <Ui.Footer>
      <Button
        variant="outline"
        disabled={attendanceSaving}
        onclick={() => (timeDialogOpen = false)}
      >
        Cancel
      </Button>
      <Button onclick={confirmPunch} disabled={attendanceSaving || !punchDirection}>
        {#if attendanceSaving}
          <Spinner class="size-4" aria-hidden="true" />
        {/if}
        {punchDirection === "time-out" ? "Confirm time out" : "Confirm time in"}
      </Button>
    </Ui.Footer>
    {/snippet}
</ResponsiveDialog>

<TaskDetailModal
  bind:open={detailOpen}
  taskId={detailTaskId}
  {projects}
  formId="submit-work-dashboard"
/>

<style>
  .dashboard {
    position: relative;
    isolation: isolate;
    display: grid;
    grid-template-rows: auto minmax(0, 1fr);
    overflow: clip;
    container: dashboard-canvas / inline-size;
    animation: arrive 420ms cubic-bezier(0.2, 0.75, 0.25, 1) both;
  }

  .dashboard-hero,
  .section-heading,
  .hero-identity,
  .hero-time {
    display: flex;
  }

  .dashboard-hero {
    flex-wrap: nowrap;
    align-items: center;
    justify-content: space-between;
    gap: 1rem;
    padding-block: 0.25rem;
    padding-inline: clamp(0.25rem, 1vw, 0.75rem);
  }

  .hero-identity {
    align-items: center;
    gap: 1rem;
    flex: 1 1 auto;
    min-inline-size: 0;
  }

  .section-heading p {
    color: color-mix(in oklab, var(--foreground) 68%, transparent);
  }

  .hero-title {
    margin: 0;
    font-size: clamp(2.25rem, 1.8rem + 1.6vw, 3.4rem);
    line-height: 1.05;
    letter-spacing: -0.055em;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .hero-time {
    flex: none;
    flex-direction: column;
    align-items: end;
    gap: 0.1rem;
    margin-inline-start: auto;
  }

  .hero-time span {
    color: color-mix(in oklab, var(--foreground) 62%, transparent);
    font-size: 0.875rem;
    line-height: 1.25;
  }

  .hero-time strong {
    font-size: 1.45rem;
    line-height: 1.1;
    letter-spacing: -0.035em;
  }

  .setup-strip {
    display: grid;
    gap: 1rem;
  }

  .section-heading {
    align-items: end;
    justify-content: space-between;
    gap: 1rem;
    padding-inline: clamp(0.25rem, 1vw, 0.75rem);
  }

  .section-heading h2 {
    margin: 0;
    font-size: clamp(1.35rem, 1.1rem + 1vw, 2rem);
    line-height: 1.1;
    letter-spacing: -0.035em;
  }

  .left-column .section-heading {
    flex-direction: column;
    align-items: start;
    gap: 0.55rem;
  }

  .left-column .section-heading h2 {
    font-size: 1.35rem;
  }

  .section-heading p {
    margin: 0.35rem 0 0;
  }

  .setup-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 15rem), 1fr));
    gap: 1rem;
  }

  .dashboard-columns {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    gap: 2rem;
    min-block-size: 0;
  }

  .dashboard-column {
    display: flex;
    min-block-size: 0;
    min-inline-size: 0;
    flex-direction: column;
    gap: 1.5rem;
  }

  .rail-scroll {
    display: flex;
    min-block-size: 0;
    flex-direction: column;
    gap: 1.5rem;
  }

  @container dashboard-canvas (inline-size >= 50rem) {
    .dashboard-columns {
      grid-template-columns:
        minmax(12rem, 0.82fr)
        minmax(0, 1.58fr)
        minmax(13rem, 0.9fr);
    }
  }

  @media (min-width: 70rem) {
    .dashboard {
      block-size: var(--page-canvas-height);
      min-block-size: 0;
    }

    .dashboard-column {
      overflow: clip;
    }

    .rail-scroll,
    .feed-scroll {
      flex: 1;
      overflow-y: auto;
      overscroll-behavior: contain;
      scrollbar-width: none;
    }

    .rail-scroll::-webkit-scrollbar {
      display: none;
    }
  }

  .rail-block {
    display: grid;
    gap: 1rem;
    padding-inline: 0.25rem;
  }

  .rail-heading h2 {
    margin: 0;
    font-size: 1.2rem;
    line-height: 1.2;
    letter-spacing: -0.025em;
  }

  .rail-heading p {
    margin: 0.3rem 0 0;
    color: color-mix(in oklab, var(--foreground) 64%, transparent);
    font-size: 0.925rem;
    line-height: 1.4;
  }

  .focus-stats {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(4.5rem, 1fr));
    margin: 0;
    padding: 0.25rem 0;
  }

  .focus-stat-icon {
    display: grid;
    inline-size: 2.6rem;
    block-size: 2.6rem;
    place-items: center;
    border-radius: 0.9rem;
    transform: rotate(45deg);
    background: color-mix(in oklab, var(--stat-color) 16%, transparent);
  }

  .focus-stat-icon :global(svg) {
    inline-size: 1.4rem;
    block-size: 1.4rem;
    transform: rotate(-45deg);
  }

  .focus-stats div {
    display: grid;
    justify-items: center;
    min-inline-size: 0;
    gap: 0.5rem;
    padding-inline: 0.75rem;
    text-align: center;
  }

  .focus-stats div + div {
    border-inline-start: 1px solid color-mix(in oklab, var(--foreground) 10%, transparent);
  }

  .focus-stats dd {
    margin: 0;
    font-size: clamp(1.9rem, 1.5rem + 1vw, 2.4rem);
    font-weight: 750;
    line-height: 1;
    letter-spacing: -0.05em;
    font-variant-numeric: tabular-nums;
  }

  .focus-stats dt {
    color: color-mix(in oklab, var(--foreground) 68%, transparent);
    font-size: 0.9rem;
    font-weight: 550;
    line-height: 1.2;
  }

  .work-feed {
    display: flex;
    min-block-size: 0;
    min-inline-size: 0;
    flex: 1;
    flex-direction: column;
    padding-inline: 0.25rem;
  }

  .feed-subheading p {
    margin: 0.35rem 0 0;
    color: color-mix(in oklab, var(--foreground) 64%, transparent);
    font-size: 0.925rem;
    line-height: 1.4;
  }

  :global(.work-tabs) {
    min-block-size: 0;
    flex: 1;
    gap: 1rem;
  }

  .feed-tabbar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    padding-inline: 0.25rem;
  }

  :global(.work-tab-list) {
    flex: none;
  }

  :global(.work-tab-list [data-slot="tabs-trigger"]) {
    min-block-size: 2.5rem;
    font-size: 0.95rem;
  }

  .feed-scroll {
    min-block-size: 0;
    flex: 1;
    padding: 0.25rem 0.25rem 0.5rem;
    scrollbar-width: none;
  }

  .feed-scroll::-webkit-scrollbar {
    display: none;
  }

  :global(.feed-panel) {
    min-inline-size: 0;
  }

  .feed-card-list {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 24rem), 1fr));
    gap: 1rem;
    padding-block-start: 0.35rem;
  }

  .feed-card {
    container-type: inline-size;
    display: grid;
    align-content: start;
    gap: 0.85rem;
    padding: clamp(0.95rem, 1.8vw, 1.15rem);
    border: 1px solid color-mix(in oklab, var(--foreground) 9%, transparent);
    border-radius: 1.5rem;
    background: color-mix(in oklab, var(--card) 90%, transparent);
    box-shadow:
      0 1.25rem 2.75rem -2.4rem color-mix(in oklab, var(--foreground) 38%, transparent),
      0 1px 0 color-mix(in oklab, var(--foreground) 4%, transparent);
  }

  .task-feed-card {
    transition:
      border-color 160ms ease,
      box-shadow 160ms ease;
  }

  .task-feed-card:focus-within {
    border-color: color-mix(in oklab, var(--primary) 34%, transparent);
    box-shadow: 0 1.5rem 3rem -2.25rem color-mix(in oklab, var(--foreground) 40%, transparent);
  }

  .feed-card-header {
    display: flex;
    align-items: flex-start;
    gap: 0.8rem;
  }

  .feed-card-icon,
  .project-icon {
    display: grid;
    inline-size: 1.35rem;
    block-size: 1.35rem;
    flex: none;
    place-items: center;
    border-radius: 0;
    background: transparent;
    color: color-mix(in oklab, var(--foreground) 82%, transparent);
  }

  :global(.feed-card-icon svg),
  :global(.project-icon svg) {
    inline-size: 1.2rem;
    block-size: 1.2rem;
  }

  .feed-card-header h3 {
    flex: 1;
    min-inline-size: 0;
    margin: 0;
    font-size: 1.12rem;
    line-height: 1.25;
    letter-spacing: -0.02em;
  }

  .feed-title-button {
    appearance: none;
    display: inline;
    margin: 0;
    padding: 0;
    border: 0;
    background: transparent;
    color: inherit;
    cursor: pointer;
    font: inherit;
    letter-spacing: inherit;
    overflow-wrap: anywhere;
    text-align: start;
  }

  .feed-title-button:hover {
    color: var(--primary);
  }

  .feed-title-button:focus-visible {
    border-radius: 0.3rem;
    outline: 2px solid var(--ring);
    outline-offset: 3px;
  }

  .feed-badges {
    display: flex;
    max-inline-size: 46%;
    flex-wrap: wrap;
    align-self: center;
    justify-content: flex-end;
    gap: 0.4rem;
    margin-inline-start: auto;
  }

  .feed-description {
    display: -webkit-box;
    overflow: hidden;
    margin: 0;
    color: color-mix(in oklab, var(--foreground) 68%, transparent);
    font-size: 0.95rem;
    line-height: 1.5;
    -webkit-box-orient: vertical;
    line-clamp: 2;
    -webkit-line-clamp: 2;
  }

  .feed-detail-grid {
    display: grid;
    grid-template-columns: minmax(0, 2fr) auto minmax(0, 2fr);
    gap: 0.75rem clamp(1rem, 4cqi, 1.5rem);
    margin: 0;
    padding-block: 0.75rem;
    border-block: 1px solid color-mix(in oklab, var(--foreground) 8%, transparent);
  }

  .feed-detail-grid div {
    min-inline-size: 0;
  }

  .feed-detail-grid dt,
  .feed-assignee span,
  .no-members {
    color: color-mix(in oklab, var(--foreground) 62%, transparent);
    font-size: 0.875rem;
    line-height: 1.35;
  }

  .feed-detail-grid dt {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .feed-detail-grid dd {
    display: -webkit-box;
    overflow: clip;
    overflow-wrap: anywhere;
    margin: 0.18rem 0 0;
    font-size: 0.98rem;
    font-weight: 700;
    line-height: 1.3;
    -webkit-box-orient: vertical;
    line-clamp: 2;
    -webkit-line-clamp: 2;
  }

  .feed-detail-grid dd.overdue {
    color: var(--destructive);
  }

  .feed-card-footer {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.9rem;
  }

  .feed-assignee,
  .project-members,
  .no-members {
    display: flex;
    min-inline-size: 0;
    align-items: center;
    gap: 0.65rem;
  }

  .feed-assignee strong {
    display: block;
    overflow-wrap: anywhere;
    font-size: 0.98rem;
    line-height: 1.3;
  }

  .queue-strip {
    display: grid;
    gap: 0.8rem;
    margin-block-end: 1rem;
  }

  .feed-subheading h3 {
    margin: 0;
    font-size: 1.05rem;
    line-height: 1.25;
  }

  .queue-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.75rem;
  }

  .queue-card {
    display: grid;
    justify-items: center;
    gap: 0.5rem;
    min-inline-size: 0;
    padding: 1.5rem 0.75rem;
    border: 1px solid color-mix(in oklab, var(--foreground) 8%, transparent);
    border-radius: 1.15rem;
    background: var(--card);
    box-shadow: 0 0.5rem 1.5rem color-mix(in oklab, var(--foreground) 5%, transparent);
    color: inherit;
    text-align: center;
    text-decoration: none;
  }

  .queue-count {
    font-size: clamp(1.9rem, 1.5rem + 1vw, 2.4rem);
    font-weight: 750;
    line-height: 1;
    letter-spacing: -0.05em;
    font-variant-numeric: tabular-nums;
  }

  .queue-label {
    color: color-mix(in oklab, var(--foreground) 68%, transparent);
    font-size: 0.9rem;
    font-weight: 550;
    line-height: 1.2;
  }

  .queue-card:focus-visible {
    outline: 2px solid var(--ring);
    outline-offset: 3px;
  }

  :global(.no-members svg) {
    inline-size: 1.05rem;
    block-size: 1.05rem;
    flex: none;
  }

  :global(.feed-empty) {
    background: color-mix(in oklab, var(--card) 72%, transparent);
  }

  .card-link {
    color: inherit;
    text-decoration: none;
  }

  .card-link:hover {
    color: var(--primary);
  }

  .card-link:focus-visible {
    outline: none;
  }

  .card-link::after {
    content: "";
    position: absolute;
    inset: 0;
    border-radius: inherit;
  }

  @container (inline-size < 25rem) {
    .feed-card-header {
      display: grid;
      grid-template-columns: auto minmax(0, 1fr);
    }

    .feed-badges {
      grid-column: 1 / -1;
      max-inline-size: none;
      justify-content: flex-start;
      margin-inline-start: 0;
    }
  }

  @media (max-width: 49.999rem) {
    .dashboard {
      padding-block-end: 5.5rem;
    }

    .hero-time {
      display: none;
    }

    .dashboard-column {
      display: none;
    }

    .dashboard[data-mobile-section="facts"] .left-column,
    .dashboard[data-mobile-section="tasks"] .center-column,
    .dashboard[data-mobile-section="actions"] .right-column {
      display: flex;
    }
  }

  [data-layout-label] {
    position: relative;
    outline: 1.5px dashed color-mix(in oklab, var(--destructive) 68%, transparent);
    outline-offset: -1.5px;
  }

  [data-label-placement="center"]::before {
    inset-inline: 0;
    width: max-content;
    margin-inline: auto;
  }

  [data-layout-label]::before {
    content: attr(data-layout-label);
    position: absolute;
    inset-block-start: 0;
    inset-inline-start: 0.35rem;
    z-index: 3;
    max-inline-size: calc(100% - 0.7rem);
    overflow: hidden;
    padding: 0.24rem 0.5rem;
    border-radius: 0.45rem;
    background: var(--foreground);
    color: var(--background);
    font-size: 0.8125rem;
    font-weight: 750;
    line-height: 1.1;
    pointer-events: none;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .dashboard::after {
    content: "Dashboard canvas";
    position: absolute;
    inset-block-end: 0.45rem;
    inset-inline-end: 0.55rem;
    z-index: 3;
    padding: 0.24rem 0.5rem;
    border-radius: 0.45rem;
    background: var(--foreground);
    color: var(--background);
    font-size: 0.8125rem;
    font-weight: 750;
    line-height: 1.1;
    pointer-events: none;
  }

  @keyframes arrive {
    from {
      opacity: 0;
      transform: translateY(8px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .dashboard {
      animation: none;
    }

    .feed-card {
      transition: none;
    }
  }
</style>
