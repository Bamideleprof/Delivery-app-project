import { apiClient } from './client';
import type { SignupPayload, LoginPayload } from '@/types/auth';
import type { TokenResponse } from '@/types/api';
import type { User } from '@/types/user';
import type { Wallet } from '@/types/wallet';

export async function signup(payload: SignupPayload): Promise<TokenResponse> {
  const res = await apiClient.post<TokenResponse>('/auth/signup', payload);
  return res.data;
}

export async function login(payload: LoginPayload): Promise<TokenResponse> {
  const res = await apiClient.post<TokenResponse>('/auth/login', payload);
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