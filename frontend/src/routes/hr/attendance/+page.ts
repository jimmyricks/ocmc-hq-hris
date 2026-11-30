import { redirect } from "@sveltejs/kit";
import type { PageLoad } from "./$types";

export const load: PageLoad = ({ url }) => {
  const periodId = url.searchParams.get("payroll_period_id");
  throw redirect(
    307,
    periodId ? `/payroll/${encodeURIComponent(periodId)}` : "/payroll",
  );
};
