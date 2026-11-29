import { apiJSON } from "$lib/api/index.js";

export type AssistantRole = "user" | "assistant";

export interface AssistantMessage {
  role: AssistantRole;
  content: string;
}

export interface AssistantUsage {
  usage_date: string;
  timezone: string;
  message_limit: number;
  messages_used: number;
  messages_remaining: number;
  provider_calls: number;
  input_tokens: number;
  output_tokens: number;
  cached_input_tokens: number;
  resets_at: string;
}

export interface AssistantConversationSummary {
  id: string;
  title: string;
  workspace_id: string | null;
  workspace_name: string;
  workspace_timezone: string | null;
  created_at: string;
  last_message_at: string;
  expires_at: string;
  provider_calls: number;
  input_tokens: number;
  output_tokens: number;
  cached_input_tokens: number;
}

export interface AssistantConversationMessage {
  id: string;
  role: AssistantRole;
  content: string;
  created_at: string;
}

export interface AssistantConversation extends AssistantConversationSummary {
  messages: AssistantConversationMessage[];
}

export interface AssistantConversationPage {
  items: AssistantConversationSummary[];
  total: number;
  page: number;
  page_size: number;
}

export interface AssistantChatRequest {
  message: string;
  conversation_id?: string;
  history?: AssistantMessage[];
  confirmation_token?: string;
}

export interface AssistantChatResponse {
  answer: string;
  conversation_id: string;
  confirmation_token?: string;
  pending_action?: {
    label: string;
  };
  usage?: AssistantUsage;
  provider_rate_limit?: Record<string, string>;
}

export async function sendAssistantMessage(
  payload: AssistantChatRequest,
): Promise<AssistantChatResponse> {
  const response = await apiJSON("/api/features/assistant/chat", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  return response.data as AssistantChatResponse;
}

export async function getAssistantUsage(): Promise<AssistantUsage> {
  const response = await apiJSON("/api/features/assistant/usage");
  return response.data as AssistantUsage;
}

export async function listAssistantConversations(
  page = 1,
  pageSize = 30,
): Promise<AssistantConversationPage> {
  const response = await apiJSON(
    `/api/features/assistant/conversations?page=${page}&page_size=${pageSize}`,
  );
  return response.data as AssistantConversationPage;
}

export async function getAssistantConversation(
  conversationId: string,
): Promise<AssistantConversation> {
  const response = await apiJSON(
    `/api/features/assistant/conversations/${conversationId}`,
  );
  return response.data as AssistantConversation;
}
