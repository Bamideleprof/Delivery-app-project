import type { UserRole } from '@/types/user';

/**
 * Translation Layer: Backend vs Frontend
 * 
 * The backend and database use 'buyer' to represent the person ordering.
 * However, in the UI, we present them as a 'Customer' because it is more 
 * user-friendly. This object is the single source of truth for that mapping.
 */
export const ROLE_LABELS: Record<UserRole, string> = {
  buyer: 'Customer',
  rider: 'Rider',
  admin: 'Admin',
};

export const getRoleLabel = (role: UserRole | string | undefined): string => {
  if (!role) return '';
  return ROLE_LABELS[role as UserRole] || role;
};