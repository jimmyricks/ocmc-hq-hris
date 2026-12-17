// Development-only account shortcuts, mirroring the web login page
// (frontend/src/routes/login/+page.svelte). Only shown when __DEV__ is true
// and EXPO_PUBLIC_DEV_QUICK_LOGIN_PASSWORD is set.

export interface QuickLoginAccount {
  label: string;
  username: string;
  password: string;
  detail?: string;
}

export interface QuickLoginGroup {
  label: string;
  accounts: QuickLoginAccount[];
}

const personaPassword = process.env.EXPO_PUBLIC_DEV_QUICK_LOGIN_PASSWORD ?? "";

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

export const quickLoginGroups: QuickLoginGroup[] =
  __DEV__ && personaPassword
    ? [
        {
          label: "Administrator",
          accounts: [
            { label: "Administrator", username: "admin", password: personaPassword },
          ],
        },
        {
          label: "HR",
          accounts: [
            { label: "Analyn", username: "hr.admin", password: personaPassword },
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
      ]
    : [];
