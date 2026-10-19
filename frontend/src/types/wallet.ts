/**
 * Wallet — matches backend WalletRead schema.
 *
 * Note: all money fields are strings. The backend serializes Python
 * Decimals as strings to preserve precision. Parse to number only
 * when doing arithmetic, never store as number.
 */
export interface Wallet {
  id: string;
  user_id: string;
  available_balance: string;
  pending_balance: string;
  total_funded: string;
  total_spent: string;
  total_earned: string;
  total_refunded: string;
  total_withdrawn: string;
  created_at: string;
}

export interface WalletTransaction {
  id: string;
  type: string;
  balance_type: string;
  amount: string;
  balance_after: string;
  reference: string | null;
  description: string | null;
  order_id: string | null;
  created_at: string;
}

export interface ReservedAccount {
  id: string;
  user_id: string;
  bank_name: string;
  bank_code: string;
  account_number: string;
  account_name: string;
  created_at: string;
}