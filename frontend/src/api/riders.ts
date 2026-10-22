import { apiClient } from './client';
import type { RiderProfile, RiderApplyPayload } from '@/types/rider';

export async function getRiderProfile(): Promise<RiderProfile> {
  const res = await apiClient.get<RiderProfile>('/riders/me');
  return res.data;
}

export async function toggleOnline(is_online: boolean): Promise<RiderProfile> {
  const res = await apiClient.patch<RiderProfile>(`/riders/online?is_online=${is_online}`);
  return res.data;
}

export async function applyAsRider(payload: RiderApplyPayload): Promise<RiderProfile> {
  const res = await apiClient.post<RiderProfile>('/riders/apply', payload);
  return res.data;
}