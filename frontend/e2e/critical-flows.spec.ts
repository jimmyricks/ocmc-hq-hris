import { expect, test, type Page } from "@playwright/test";

const password = process.env.E2E_TEST_PASSWORD ?? "test-only-change-me";
const employee = process.env.E2E_EMPLOYEE_USERNAME ?? "e2e.employee";
const hr = process.env.E2E_HR_USERNAME ?? "e2e.hr";
const manager = process.env.E2E_MANAGER_USERNAME ?? "e2e.manager";

async function login(page: Page, username: string) {
  await page.goto("/login");
  await expect(page.locator('form[data-hydrated="true"]')).toBeVisible();
  await page.getByLabel("Username").fill(username);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: "Login" }).click();
  await expect(page).toHaveURL(/\/dashboard$/);
}

test("employee dashboard avoids payroll-period reads and backend denies them", async ({
  page,
}) => {
  const payrollPeriodRequests: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/api/entity/payroll_period/list")) {
      payrollPeriodRequests.push(request.url());
    }
  });

  await login(page, employee);
  await expect(page.getByText("Paid to you")).toBeVisible();
  await expect(page.getByRole("heading", { name: "DTR / Logs" })).toBeVisible();
  expect(payrollPeriodRequests).toEqual([]);

  const deniedStatus = await page.evaluate(async () => {
    const token = localStorage.getItem("token");
    const response = await fetch(
      "/api/entity/payroll_period/list?page=1&page_size=25",
      { headers: { Authorization: `Bearer ${token}` } },
    );
    return response.status;
  });
  expect(deniedStatus).toBe(403);
});

test("employee time punches receive an HR decision", async ({ page, browser }) => {
  await login(page, employee);
  await page.getByRole("button", { name: "Time in" }).click();
  await expect(page.getByRole("button", { name: "Time out" })).toBeVisible();
  await page.getByRole("button", { name: "Time out" }).click();
  const punchedDtr = await page.evaluate(async () => {
    const response = await fetch("/api/attendance/today", {
      headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
    });
    const body = await response.json();
    return body.data.records.find(
      (record: { status: string }) => record.status === "pending",
    );
  });
  expect(punchedDtr?.id).toBeTruthy();

  const hrPage = await browser.newPage();
  await login(hrPage, hr);
  const payrollPeriod = await hrPage.evaluate(async (workDate: string) => {
    const token = localStorage.getItem("token");
    const periodsResponse = await fetch(
      "/api/entity/payroll_period/list?page=1&page_size=200",
      { headers: { Authorization: `Bearer ${token}` } },
    );
    const periodsBody = await periodsResponse.json();
    const periods = periodsBody.data ?? periodsBody.items ?? [];
    let period = periods.find(
      (item: { start_date: string; end_date: string }) =>
        item.start_date.slice(0, 10) <= workDate &&
        item.end_date.slice(0, 10) >= workDate,
    );
    if (!period) {
      const [year, month, day] = workDate.split("-").map(Number);
      const startDay = day <= 14 ? 1 : 15;
      const endDay =
        day <= 14 ? 14 : new Date(Date.UTC(year, month, 0)).getUTCDate();
      const startDate = `${year}-${String(month).padStart(2, "0")}-${String(startDay).padStart(2, "0")}`;
      const endDate = `${year}-${String(month).padStart(2, "0")}-${String(endDay).padStart(2, "0")}`;
      const createResponse = await fetch("/api/payroll/periods", {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          label: `Attendance E2E ${Date.now()}`,
          period_type: "bi_monthly",
          start_date: startDate,
          end_date: endDate,
        }),
      });
      const created = await createResponse.json();
      if (!createResponse.ok) {
        throw new Error(created.detail ?? created.message ?? "Period creation failed");
      }
      period = created.data;
    }
    return period.id as string;
  }, punchedDtr.work_date);

  await hrPage.goto(
    `/hr/attendance?payroll_period_id=${encodeURIComponent(payrollPeriod)}`,
  );
  await expect(
    hrPage.getByRole("region", { name: "Attendance review queue" }),
  ).toHaveAttribute("aria-busy", "false");
  const employeeGroup = hrPage.locator(
    `[data-user-id="${punchedDtr.user_id}"]`,
  );
  await expect(employeeGroup).toBeVisible();
  await employeeGroup.getByRole("button", { name: /Review DTRs for/ }).click();
  const dialog = hrPage.getByRole("dialog");
  await expect(dialog.getByRole("table")).toBeVisible();
  const approveButton = dialog.getByRole("button", {
    name: /Approve \d+ pending DTRs/,
  });
  const decisionResponse = hrPage.waitForResponse((response) =>
    /\/api\/attendance\/hr\/payroll-periods\/[^/]+\/employees\/[^/]+\/approve$/.test(
      new URL(response.url()).pathname,
    ),
  );
  await approveButton.click();
  expect((await decisionResponse).status()).toBe(200);
  await expect(employeeGroup).toHaveCount(0);
  await hrPage.close();
});

test("assigned task submission can be approved by a manager", async ({
  page,
  browser,
}) => {
  const assignmentId = process.env.E2E_TASK_ASSIGNMENT_ID ?? "e2e-assignment";

  await login(page, employee);
  const submission = await page.evaluate(async (taskAssignmentId) => {
    const response = await fetch("/api/project-tasks/submissions", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${localStorage.getItem("token")}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        task_assignment_id: taskAssignmentId,
        content: "Playwright test deliverable",
      }),
    });
    return { status: response.status, body: await response.json() };
  }, assignmentId);
  expect(submission.status, JSON.stringify(submission.body)).toBe(200);

  const managerPage = await browser.newPage();
  await login(managerPage, manager);
  const approval = await managerPage.evaluate(
    async (submissionId: string) => {
      const response = await fetch(
        `/api/project-tasks/submissions/${submissionId}/approve`,
        {
          method: "POST",
          headers: {
            Authorization: `Bearer ${localStorage.getItem("token")}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ decision: "approved" }),
        },
      );
      return { status: response.status, body: await response.json() };
    },
    submission.body.data.id,
  );
  expect(approval.status, JSON.stringify(approval.body)).toBe(200);
  await managerPage.close();
});

test("HR payroll generation creates a draft without a payment request", async ({
  page,
}) => {
  const paymentRequests: string[] = [];
  page.on("request", (request) => {
    if (/\/(payments|disbursements)(\/|$)/.test(new URL(request.url()).pathname)) {
      paymentRequests.push(request.url());
    }
  });

  await login(page, hr);
  const period = await page.evaluate(async () => {
    const response = await fetch("/api/payroll/periods", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${localStorage.getItem("token")}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        label: "Playwright draft-only period",
        period_type: "bi_monthly",
        start_date: "2026-11-01",
        end_date: "2026-11-14",
      }),
    });
    return { status: response.status, body: await response.json() };
  });
  expect(period.status).toBe(200);

  const generation = await page.evaluate(async (periodId: string) => {
    const response = await fetch("/api/payroll/periods/generate", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${localStorage.getItem("token")}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ payroll_period_id: periodId }),
    });
    return { status: response.status, body: await response.json() };
  }, period.body.data.id);
  expect(generation.status).toBe(200);
  expect(paymentRequests).toEqual([]);
});
