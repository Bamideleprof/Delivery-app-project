import { apiClient } from './client';
import type { Wallet, WalletTransaction, ReservedAccount } from '@/types/wallet';

export async function getWallet(): Promise<Wallet> {
  const res = await apiClient.get<Wallet>('/wallet');
  return res.data;
}

export async function getTransactions(): Promise<WalletTransaction[]> {
  const res = await apiClient.get<{ items: WalletTransaction[] }>('/wallet/transactions');
  return res.data.items;
}

export async function initiateTopup(): Promise<ReservedAccount> {
  const res = await apiClient.post<ReservedAccount>('/wallet/topup/initiate');
  return res.data;
}