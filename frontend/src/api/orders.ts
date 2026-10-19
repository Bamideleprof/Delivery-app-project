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

export async function getMyOrders(): Promise<Order[]> {
  const res = await apiClient.get<Order[]>('/orders');
  return res.data;
}

export async function createOrder(payload: CreateOrderPayload): Promise<Order> {
  const res = await apiClient.post<Order>('/orders', payload);
  return res.data;
}