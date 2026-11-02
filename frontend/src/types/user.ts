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

// // src/lib/constants.ts
// import type { UserRole } from '@/types/user';

// /**
//  * Translation Layer: Backend vs Frontend
//  * Backend/DB: 'buyer'  →  UI: 'Customer'
//  */
// export const ROLE_LABELS: Record<UserRole, string> = {
//   buyer: 'Customer',
//   rider: 'Rider',
//   admin: 'Admin',
// };

// export const ROLES: UserRole[] = ['buyer', 'rider', 'admin'];

// /**
//  * Accepts backend ('buyer') OR any legacy/UI variant ('customer').
//  * Always returns a non-empty string so it's safe to render.
//  */
// export const getRoleLabel = (role?: UserRole | string | null): string => {
//   if (!role) return 'User';
//   const key = role.toLowerCase();
//   if (key === 'customer') return 'Customer'; // legacy alias
//   return ROLE_LABELS[key as UserRole] ?? role;
// };

// /** Where each role lands after login. Backend key: 'buyer'. */
// export const getRoleHome = (role?: UserRole | string | null): string => {
//   const key = (role ?? '').toLowerCase();
//   if (key === 'admin') return '/admin';
//   if (key === 'rider') return '/rider';
//   if (key === 'buyer' || key === 'customer') return '/dashboard';
//   return '/login';
// };

// /** Tailwind classes for role badges */
// export const getRoleBadgeClass = (role?: UserRole | string | null): string => {
//   const key = (role ?? '').toLowerCase();
//   if (key === 'admin')
//     return 'bg-purple-100 text-purple-700 dark:bg-purple-900/40 dark:text-purple-300';
//   if (key === 'rider')
//     return 'bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300';
//   return 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300';
// };