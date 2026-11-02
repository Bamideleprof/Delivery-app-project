import { apiClient } from './client';
import type { Order } from '@/types/order';
import type { RiderProfile } from '@/types/rider';

export interface AdminOrderListResponse {
  items: Order[];
  total: number;
  limit: number;
  offset: number;
}

export async function getPendingRiders(): Promise<RiderProfile[]> {
  const res = await apiClient.get<RiderProfile[]>('/admin/riders/pending');
  return res.data;
}

export async function approveRider(profileId: string): Promise<RiderProfile> {
  const res = await apiClient.post<RiderProfile>(`/admin/riders/${profileId}/approve`);
  return res.data;
}

export async function rejectRider(profileId: string, reason: string): Promise<RiderProfile> {
  const res = await apiClient.post<RiderProfile>(`/admin/riders/${profileId}/reject`, { reason });
  return res.data;
}

export async function getAllAdminOrders(): Promise<AdminOrderListResponse> {
  const res = await apiClient.get<AdminOrderListResponse>('/admin/orders');
  return res.data;
}

export async function getAdminDisputes(): Promise<AdminOrderListResponse> {
  const res = await apiClient.get<AdminOrderListResponse>('/admin/disputes?include_resolved=true');
  return res.data;
}

export async function resolveDispute(orderId: string, action: 'refund_buyer' | 'pay_rider', notes: string): Promise<Order> {
  const res = await apiClient.post<Order>(`/admin/orders/${orderId}/resolve`, { 
    action, 
    resolution_notes: notes 
  });
  return res.data;
}

export interface AdminAnalytics {
  total_revenue: number;
  trips_today: number;
  total_users: number;
  online_riders: number;
}

export interface AdminUser {
  id: string;
  full_name: string;
  phone: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export async function getAnalytics(): Promise<AdminAnalytics> {
  const res = await apiClient.get<AdminAnalytics>('/admin/analytics');
  return res.data;
}

export async function getUsers(search: string = ''): Promise<AdminUser[]> {
  const res = await apiClient.get<AdminUser[]>(`/admin/users?search=${search}`);
  return res.data;
}

export async function toggleUserBan(id: string): Promise<void> {
  await apiClient.patch(`/admin/users/${id}/toggle-ban`);
}

export interface SupportTicket {
  id: string;
  session_id: string;
  question: string;
  status: string;
  created_at: string;
  role: string;
}

export async function getSupportTickets(): Promise<SupportTicket[]> {
  const res = await apiClient.get<SupportTicket[]>('/support/tickets');
  return res.data;
}

export async function resolveSupportTicket(id: string): Promise<void> {
  await apiClient.patch(`/support/tickets/${id}/resolve`);
}


export interface OrderMessage {
  id: string;
  sender_id: string;
  message_type: string;
  content: string;
  created_at: string;
  attachment_url: string | null;
}

export async function getOrderMessages(orderId: string): Promise<OrderMessage[]> {
  const res = await apiClient.get<OrderMessage[]>(`/admin/orders/${orderId}/messages`);
  return res.data;
}

export interface OnlineRider {
  id: string;
  name: string;
  lat: number;
  lng: number;
  bike: string;
}

export async function getOnlineRiders(): Promise<OnlineRider[]> {
  const res = await apiClient.get<OnlineRider[]>('/admin/riders/online');
  return res.data;
}

// summary chats for admin 
export async function getDisputeSummary(orderId: string): Promise<{ summary: string }> {
  const res = await apiClient.post<{ summary: string }>(`/ai/summarize-dispute/${orderId}`);
  return res.data;
}