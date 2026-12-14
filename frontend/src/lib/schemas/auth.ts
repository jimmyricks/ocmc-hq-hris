import { z } from "zod";

export const loginSchema = z.object({
  username: z.string().trim().min(1, "Enter your username or email.").max(128),
  password: z.string().min(1, "Enter your password.").max(1024),
});

export type LoginFormData = z.infer<typeof loginSchema>;

export const registerSchema = z.object({
  username: z
    .string()
    .trim()
    .min(3, "Choose at least 3 characters.")
    .max(100, "Choose at most 100 characters.")
    .regex(/^[a-zA-Z0-9_.-]+$/, "Use only letters, numbers, dots, underscores, and hyphens."),
  full_name: z.string().trim().min(1, "Enter your full name.").max(255),
  password: z
    .string()
    .min(12, "Choose at least 12 characters.")
    .max(128, "Choose at most 128 characters."),
});

export type RegisterFormData = z.infer<typeof registerSchema>;
