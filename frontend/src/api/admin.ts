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
  const res = await apiClient.get<AdminOrderListResponse>('/admin/disputes');
  return res.data;
}

export async function resolveDispute(orderId: string, action: 'refund_buyer' | 'pay_rider', notes: string): Promise<Order> {
  const res = await apiClient.post<Order>(`/admin/orders/${orderId}/resolve`, { 
    action, 
    resolution_notes: notes 
  });
  return res.data;
}