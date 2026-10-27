import type { ReactNode } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { Package } from 'lucide-react';
import { ThemeToggle } from './ThemeToggle';
import { useAuth } from '@/hooks/useAuth';
import { cn } from '@/lib/cn';
import { SupportWidget } from './SupportWidget';

export interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: { children: ReactNode }) {
  const { user } = useAuth();

  return (
    <div className="min-h-screen flex flex-col">
      <header className="sticky top-0 z-30 bg-white/80 dark:bg-zinc-950/80 backdrop-blur-md border-b border-gray-200 dark:border-zinc-800">
        <div className="max-w-7xl mx-auto px-4 md:px-8 h-16 flex items-center justify-between gap-4">
          <Link
            to={user?.role === 'rider' ? '/rider' : user?.role === 'admin' ? '/admin' : '/buyer'}
            className="flex items-center gap-2 font-bold text-lg">
            <span className="inline-flex items-center justify-center w-9 h-9 bg-primary text-white rounded-lg shadow-sm">
              <Package className="w-5 h-5" strokeWidth={2.5} />
            </span>
            <span className="hidden sm:inline">Delivery App</span>
          </Link>

          {user?.role === 'buyer' && (
            <nav className="hidden md:flex items-center gap-1">
              <NavItem to="/buyer">Dashboard</NavItem>
              <NavItem to="/wallet">Wallet</NavItem>
            </nav>
          )}


          <div className="flex items-center gap-3">
            <ThemeToggle />
          </div>
        </div>
      </header>

      <main className="flex-1">{children}</main>
      <SupportWidget />
    </div>
  );
}

function NavItem({ to, children }: { to: string; children: ReactNode }) {
  return (
    <NavLink to={to} className={({ isActive }) => cn("px-3 py-2 text-sm font-medium rounded-md transition-colors", isActive ? "text-primary bg-primary-light dark:bg-orange-950" : "text-gray-600 hover:bg-gray-100 dark:text-gray-400 dark:hover:bg-zinc-800")}>
      {children}
    </NavLink>
  );
}