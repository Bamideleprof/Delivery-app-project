import { apiClient } from './client';
import type { User } from '@/types/user';

export async function getMyProfile(): Promise<User> {
  const res = await apiClient.get('/users/me');
  return res.data;
}

export async function updateProfile(data: any): Promise<User> {
  const res = await apiClient.patch('/users/me', data);
  return res.data;
}

export async function updatePassword(data: any): Promise<void> {
  await apiClient.patch('/users/me/password', data);
}