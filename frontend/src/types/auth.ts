import type { UserRole } from './user';

export interface LoginPayload {
  identifier: string; // email or phone number
  password: string;
}

export interface SignupPayload {
  full_name: string;
  email: string;
  password: string;
  phone?: string;
  role: Exclude<UserRole, 'admin'>; // cannot self-register as admin
}