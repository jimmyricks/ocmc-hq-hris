<script lang="ts">
  import { Button } from "$lib/components/ui/button/index.js";
  import { onMount } from "svelte";
  import { dev } from "$app/environment";
  import { env } from "$env/dynamic/public";
  import { getToken, hasSessionHint } from "$lib/auth";
  import { useAppState } from "$lib/app-state.svelte.js";
  import LoginForm from "$lib/components/login-form.svelte";
  import WorkspaceLoadingScreen from "$lib/components/workspace-loading-screen.svelte";
  import { defaults, superForm } from "sveltekit-superforms/client";
  import { zod4Client } from "sveltekit-superforms/adapters";
  import { loginSchema } from "$lib/schemas/auth";

  type QuickLoginAccount = {
    label: string;
    username: string;
    password: string;
    detail?: string;
  };

  type QuickLoginGroup = {
    label: string;
    accounts: QuickLoginAccount[];
  };

  const personaPassword = env.PUBLIC_DEV_QUICK_LOGIN_PASSWORD ?? "";
  const personaWorkspaces = [
    {
      label: "One Heart Creative Studio",
      key: "oneheart",
      supervisor: "Roxanne",
      employees: ["Iven", "Earl"],
    },
    {
      label: "4th Street Recording Studio",
      key: "fourthstreet",
      supervisor: "Jen",
      employees: ["Jim", "Employee 2"],
    },
    {
      label: "OC Clothing",
      key: "occlothing",
      supervisor: "Supervisor",
      employees: ["Employee 1", "Employee 2"],
    },
    {
      label: "Bahandi Entertainment",
      key: "bahandi",
      supervisor: "Kenneth",
      employees: ["Lorenz", "Jhason"],
    },
  ] as const;
  const quickLoginGroups: QuickLoginGroup[] = !dev ? [] : [
    {
      label: "Administrator",
      accounts: [
        {
          label: "Administrator",
          username: "admin",
          password: personaPassword,
        },
      ],
    },
    {
      label: "HR",
      accounts: [
        {
          label: "Analyn",
          username: "hr.admin",
          password: personaPassword,
        },
      ],
    },
    {
      label: "Supervisors",
      accounts: personaWorkspaces.map(({ label, key, supervisor }) => ({
        label: supervisor,
        username: `supervisor.${key}`,
        password: personaPassword,
        detail: label,
      })),
    },
    {
      label: "Employees",
      accounts: personaWorkspaces.flatMap(({ label, key, employees }) => [
        {
          label: employees[0],
          username: `employee.${key}.1`,
          password: personaPassword,
          detail: label,
        },
        {
          label: employees[1],
          username: `employee.${key}.2`,
          password: personaPassword,
          detail: label,
        },
      ]),
    },
  ];

  const appState = useAppState();
  let error = $state("");
  let loading = $state(false);
  let redirecting = $state(false);
  let hydrated = $state(false);
  const loginAdapter = zod4Client(loginSchema);
  const loginForm = superForm(defaults({ username: "", password: "" }, loginAdapter), {
    SPA: true,
    id: "login-form",
    validators: loginAdapter,
    validationMethod: "onsubmit",
    onUpdate: async ({ form }) => {
      if (form.valid) await signIn(form.data.username, form.data.password);
    },
  });

  onMount(() => {
    hydrated = true;
    if (getToken()) {
      window.location.replace("/dashboard");
    }
  });

  async function signIn(user: string, pass: string) {
    error = "";
    loading = true;
    try {
      await appState.signIn(user, pass);
      redirecting = true;
      window.location.replace("/dashboard");
    } catch (err: any) {
      error = err.message || "Login failed";
    } finally {
      loading = false;
    }
  }

  async function quickLogin(account: QuickLoginAccount) {
    loginForm.form.update((form) => ({
      ...form,
      username: account.username,
      password: account.password,
    }));
    await signIn(account.username, account.password);
  }
</script>

{#if loading || redirecting}
  <WorkspaceLoadingScreen
    message="Checking your account access..."
  />
{:else}
  <div
    class="flex min-h-svh flex-col items-center justify-center gap-6 bg-background p-6 md:p-10"
  >
    <div class="flex w-full max-w-sm flex-col gap-6">
      <LoginForm
        formState={loginForm.form}
        formErrors={loginForm.errors}
        formEnhance={loginForm.enhance}
        {hydrated}
        {loading}
        {error}
      />
      {#if dev}
        <section aria-labelledby="quick-login-heading" class="border-t border-border pt-6">
          <div class="mb-4 flex flex-col gap-1">
            <h2 id="quick-login-heading" class="text-base font-semibold">Quick login</h2>
            <p class="text-sm text-muted-foreground">
              Development account shortcuts.
            </p>
          </div>
          <div class="flex flex-col gap-4">
            {#each quickLoginGroups as group (group.label)}
              <div>
                <h3 class="mb-2 text-sm font-medium text-foreground">
                  {group.label}
                </h3>
                <div class="grid gap-2">
                  {#each group.accounts as account (account.username)}
                    <Button variant="outline" type="button"
                      class="w-full justify-between font-normal"
                      onclick={() => quickLogin(account)}
                      disabled={loading || !account.password}
                    >
                      <span class="truncate">{account.label}</span>
                      <span class="truncate text-muted-foreground">
                        {account.detail ?? account.username}
                      </span>
                    </Button>
                  {/each}
                </div>
              </div>
            {/each}
          </div>
        </section>
      {/if}
    </div>
  </div>
{/if}
