import { apiClient } from './client';
import type { Message } from '@/types/message';

export async function getChatHistory(orderId: string): Promise<Message[]> {
  const res = await apiClient.get<{ items: Message[] }>(`/chat/orders/${orderId}/messages`);
  return res.data.items;
}

export async function markMessagesRead(orderId: string): Promise<void> {
  await apiClient.post(`/chat/orders/${orderId}/read`);
}