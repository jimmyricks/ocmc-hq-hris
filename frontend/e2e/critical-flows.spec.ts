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

  const hrPage = await browser.newPage();
  await login(hrPage, hr);
  await hrPage.goto("/hr/attendance");
  await expect(
    hrPage.getByRole("region", { name: "Attendance review queue" }),
  ).toHaveAttribute("aria-busy", "false");
  const approveButton = hrPage.getByRole("button", { name: "Approve" }).first();
  await expect(approveButton).toBeVisible();
  const decisionResponse = hrPage.waitForResponse((response) =>
    /\/api\/attendance\/hr\/[^/]+\/decision$/.test(
      new URL(response.url()).pathname,
    ),
  );
  await approveButton.click();
  expect((await decisionResponse).status()).toBe(200);
  await expect(hrPage.getByRole("button", { name: "Approve" })).toHaveCount(0);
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
