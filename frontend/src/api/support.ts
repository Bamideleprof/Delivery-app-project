import { apiClient } from './client';

export interface SupportAskPayload {
  question: string;
  force_escalation?: boolean;
  session_id: string;
  role?: string;
}

export interface SupportSource {
  title: string;
  category: string;
}

export interface SupportActionButton {
  label: string;
  path: string;
}

export interface SupportAskResponse {
  answer: string;
  escalated: boolean;
  sources: SupportSource[];
  action?: SupportActionButton | null;
}

export async function askSupport(payload: SupportAskPayload): Promise<SupportAskResponse> {
  const res = await apiClient.post<SupportAskResponse>('/support/ask', payload);
  return res.data;
}