import { z } from "zod";

export const loginSchema = z.object({
  username: z.string().trim().min(1, "Enter your username.").max(128),
  password: z.string().min(1, "Enter your password.").max(1024),
});

export type LoginFormData = z.infer<typeof loginSchema>;
