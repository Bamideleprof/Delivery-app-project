/**
 * NOTE ON TERMINOLOGY:
 * The backend and database use the role 'buyer' to represent the person 
 * ordering a delivery. 
 * However, in the User Interface, we refer to them as a 'Customer' 
 * because it is more user-friendly.
 */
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