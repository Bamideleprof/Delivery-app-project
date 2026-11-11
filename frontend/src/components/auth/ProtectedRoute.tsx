// src/components/auth/ProtectedRoute.tsx
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import type { ReactNode } from 'react';

// ✅ Export this helper so Login.tsx and Landing.tsx can use it
export function dashboardForRole(role?: string | null): string {
  switch ((role ?? '').toLowerCase()) {
    case 'admin':
      return '/admin';
    case 'rider':
      return '/rider';
    case 'buyer':
    case 'customer':
    default:
      return '/buyer';
  }
}

interface ProtectedRouteProps {
  children: ReactNode;
  role?: 'buyer' | 'rider' | 'admin';
}

export function ProtectedRoute({ children, role }: ProtectedRouteProps) {
  const { user, loading } = useAuth();
  const location = useLocation();

  // 1. Wait for auth to load
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="w-8 h-8 border-2 border-emerald-600 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  // 2. Not logged in? Send to login
  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  // 3. If a specific role is required, check it (case-insensitive)
  if (role && user.role.toLowerCase() !== role) {
    // User is logged in, but wrong role. Send them to their correct dashboard.
    return <Navigate to={dashboardForRole(user.role)} replace />;
  }

  // 4. Authorized!
  return <>{children}</>;
}