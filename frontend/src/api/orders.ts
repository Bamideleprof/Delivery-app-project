import { apiClient } from './client';
import type { Order, ItemSize } from '@/types/order';

export interface CreateOrderPayload {
  pickup_address: string;
  dropoff_address: string;
  recipient_name: string;
  recipient_phone: string;
  item_description: string;
  item_size: ItemSize;
  proposed_price: string;
}

export interface AdminOrderListResponse {
  items: Order[];
  total: number;
  limit: number;
  offset: number;
}

// --- Buyer Endpoints ---
export async function getMyOrders(): Promise<Order[]> {
  const res = await apiClient.get<Order[]>('/orders');
  return res.data;
}

export async function createOrder(payload: CreateOrderPayload): Promise<Order> {
  const res = await apiClient.post<Order>('/orders', payload);
  return res.data;
}

export async function getOrder(id: string): Promise<Order> {
  const res = await apiClient.get<Order>(`/orders/${id}`);
  return res.data;
}

export async function cancelOrder(id: string, reason: string): Promise<Order> {
  const res = await apiClient.post<Order>(`/orders/${id}/cancel`, { reason });
  return res.data;
}

export async function disputeOrder(id: string, reason: string): Promise<Order> {
  const res = await apiClient.post<Order>(`/orders/${id}/dispute`, { reason });
  return res.data;
}

export async function confirmOrder(id: string): Promise<Order> {
  const res = await apiClient.post<Order>(`/orders/${id}/confirm`);
  return res.data;
}

export async function acceptPrice(id: string): Promise<Order> {
  const res = await apiClient.post<Order>(`/orders/${id}/accept-price`);
  return res.data;
}

export async function payOrder(id: string): Promise<Order> {
  const res = await apiClient.post<Order>(`/orders/${id}/pay`);
  return res.data;
}

export async function rateRider(orderId: string, score: number, comment?: string): Promise<void> {
  await apiClient.post(`/orders/${orderId}/rate`, { score, comment });
}

// --- Rider Endpoints ---
export async function getAvailableOrders(): Promise<Order[]> {
  const res = await apiClient.get<Order[]>('/orders/available');
  return res.data;
}

export async function acceptOrder(id: string): Promise<Order> {
  const res = await apiClient.post<Order>(`/orders/${id}/accept`);
  return res.data;
}

export async function getRiderOrders(): Promise<Order[]> {
  const res = await apiClient.get<Order[]>('/orders/rider');
  return res.data;
}

export async function markPickedUp(id: string): Promise<Order> {
  const res = await apiClient.post<Order>(`/orders/${id}/picked-up`);
  return res.data;
}


export async function markInTransit(id: string): Promise<Order> {
  const res = await apiClient.post<Order>(`/orders/${id}/in-transit`);
  return res.data;
}

export async function markArrived(id: string): Promise<Order> {
  const formData = new FormData();
  const res = await apiClient.post<Order>(`/orders/${id}/rider-arrived`, formData);
  return res.data;
}

export async function parseAddressFromImage(file: File): Promise<{
  recipient_name: string;
  recipient_phone: string;
  dropoff_address: string;
}> {
  const formData = new FormData();
  formData.append('file', file);
  const res = await apiClient.post('/ai/parse-address', formData);
  return res.data;
}

export async function suggestPrice(payload: {
  pickup_address: string;
  dropoff_address: string;
  item_size: string;
}): Promise<{ suggested_price: number }> {
  const res = await apiClient.post('/ai/suggest-price', payload);
  return res.data;
}

export async function verifyDeliveryPhoto(file: File): Promise<{ status: string }> {
  const formData = new FormData();
  formData.append('file', file);
  const res = await apiClient.post('/ai/verify-delivery-photo', formData);
  return res.data;
}

export async function markArrivedWithPhoto(id: string, file: File): Promise<Order> {
  const formData = new FormData();
  formData.append('file', file);
  const res = await apiClient.post<Order>(`/orders/${id}/rider-arrived`, formData);
  return res.data;
}