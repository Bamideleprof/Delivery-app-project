import { apiClient } from './client';
import type { TokenResponse } from '@/types/api';
import type { User, UserRole } from '@/types/user';
import type { Wallet } from '@/types/wallet';

export interface LoginPayload {
  phone: string;
  password: string;
}

export interface SignupPayload {
  phone: string;
  full_name: string;
  password: string;
  role: Exclude<UserRole, 'admin'>; // cannot self-register as admin
  email?: string;
}

export async function login(payload: LoginPayload): Promise<TokenResponse> {
  const res = await apiClient.post<TokenResponse>('/auth/login', payload);
  return res.data;
}

export async function signup(payload: SignupPayload): Promise<TokenResponse> {
  const res = await apiClient.post<TokenResponse>('/auth/signup', payload);
  return res.data;
}

export async function fetchMe(): Promise<User> {
  const res = await apiClient.get<User>('/auth/me');
  return res.data;
}

export async function fetchWallet(): Promise<Wallet> {
  const res = await apiClient.get<Wallet>('/wallet');
  return res.data;
}