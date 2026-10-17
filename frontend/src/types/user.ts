export type UserRole = 'buyer' | 'rider' | 'admin';

export interface User {
  id: string;
  phone: string;
  email: string | null;
  full_name: string;
  role: UserRole;
  profile_photo: string | null;
  is_verified: boolean;
  is_active: boolean;
  created_at: string;
}