import { z } from "zod";

export const employeeRateSchema = z.object({
  workspace_id: z.string().min(1, "Choose a workspace."),
  user_id: z.string().min(1, "Choose an employee."),
  task_type_id: z.string().min(1, "Choose a task type."),
  rate: z.coerce
    .number()
    .finite()
    .positive("Rate must be greater than zero.")
    .refine((value) => Number.isInteger(value * 100), "Rate may have at most two decimal places."),
});
