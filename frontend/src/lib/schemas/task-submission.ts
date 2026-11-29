import { z } from "zod";

export const taskSubmissionSchema = z
  .object({
    submissionMode: z.enum(["link", "text"]),
    externalLink: z.string().max(2048).default(""),
    content: z.string().max(20000).default(""),
    notes: z.string().max(1000).default(""),
  })
  .superRefine((submission, context) => {
    if (submission.submissionMode === "text") {
      if (!submission.content.trim()) {
        context.addIssue({
          code: "custom",
          path: ["content"],
          message: "Add the completed work before submitting.",
        });
      }
      return;
    }

    try {
      const url = new URL(submission.externalLink);
      if (!["http:", "https:"].includes(url.protocol)) throw new Error();
    } catch {
      context.addIssue({
        code: "custom",
        path: ["externalLink"],
        message: "Enter a complete HTTP or HTTPS link.",
      });
    }
  });
