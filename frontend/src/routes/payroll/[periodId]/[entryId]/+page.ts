import { redirect } from "@sveltejs/kit";
import type { PageLoad } from "./$types";

export const load: PageLoad = ({ params }) => {
  redirect(
    307,
    `/payroll/${encodeURIComponent(params.periodId)}?entry=${encodeURIComponent(params.entryId)}`,
  );
};
