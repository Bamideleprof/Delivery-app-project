// src/components/layout/AppShell.tsx
import type { ReactNode } from 'react';
import { Link, NavLink, useLocation } from 'react-router-dom';
import { 
  Package, 
  Home, 
  Wallet, 
  MessageSquare, 
  User as UserIcon, 
  BarChart3, 
  Users, 
  Search, 
  History, 
  ClipboardList, MapPin
} from 'lucide-react';
import { ThemeToggle } from './ThemeToggle';
import { useAuth } from '@/hooks/useAuth';
import { cn } from '@/lib/cn';

export function AppShell({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const location = useLocation();
  const dashboardPath = user?.role === 'rider' ? '/rider' : user?.role === 'admin' ? '/admin' : '/buyer';

  return (
    <div className="min-h-screen flex flex-col">
      <header className="sticky top-0 z-30 bg-white/80 dark:bg-zinc-950/80 backdrop-blur-md border-b border-gray-200 dark:border-zinc-800">
        <div className="max-w-7xl mx-auto px-4 md:px-8 h-16 flex items-center justify-between gap-4">
          <Link to={dashboardPath} className="flex items-center gap-2 font-bold text-lg">
            <span className="inline-flex items-center justify-center w-9 h-9 bg-primary text-white rounded-lg shadow-sm">
              <Package className="w-5 h-5" strokeWidth={2.5} />
            </span>
            <span className="hidden sm:inline">Delivery App</span>
          </Link>
          <div className="flex items-center gap-3">
            <ThemeToggle />
            {/* Top-Right Profile Icon (The ONLY way to access profile on mobile now) */}
            <Link to="/profile" className="p-2 rounded-full hover:bg-gray-100 dark:hover:bg-zinc-800 transition-colors" title="My Profile">
              <UserIcon className="w-5 h-5 text-gray-600 dark:text-gray-300" />
            </Link>
          </div>
        </div>
      </header>

      <main className="flex-1 pb-16 md:pb-0">{children}</main>

      {/* ADMIN MOBILE NAV */}
      {user?.role === 'admin' && (
        <nav className="md:hidden fixed bottom-0 left-0 right-0 z-40 bg-white dark:bg-zinc-950 border-t border-gray-200 dark:border-zinc-800 flex justify-around items-center h-14 sm:h-16 pb-safe">
          <AdminNavItem to="/admin?tab=analytics" currentPath={location.search} icon={<BarChart3 />} label="Stats" />
          <AdminNavItem to="/admin?tab=orders" currentPath={location.search} icon={<Package />} label="Orders" />
          <AdminNavItem to="/admin?tab=support" currentPath={location.search} icon={<MessageSquare />} label="Support" />
          <AdminNavItem to="/admin?tab=users" currentPath={location.search} icon={<Users />} label="Users" />
          <AdminNavItem to="/admin?tab=map" currentPath={location.search} icon={<MapPin />} label="Map" />
        </nav>
      )}

      {/* CUSTOMER MOBILE NAV (4 Tabs, no Profile) */}
      {user?.role === 'buyer' && (
        <nav className="md:hidden fixed bottom-0 left-0 right-0 z-40 bg-white dark:bg-zinc-950 border-t border-gray-200 dark:border-zinc-800 flex justify-around items-center h-14 sm:h-16 pb-safe">
          <MobileNavItem to="/buyer" icon={<Home />} label="Home" exact />
          <MobileNavItem to="/buyer/orders" icon={<ClipboardList />} label="Orders" />
          <MobileNavItem to="/buyer/search" icon={<Search />} label="Search" />
          <MobileNavItem to="/wallet" icon={<Wallet />} label="Wallet" />
        </nav>
      )}

      {/* RIDER MOBILE NAV (3 Tabs, no Profile) */}
      {user?.role === 'rider' && (
        <nav className="md:hidden fixed bottom-0 left-0 right-0 z-40 bg-white dark:bg-zinc-950 border-t border-gray-200 dark:border-zinc-800 flex justify-around items-center h-14 sm:h-16 pb-safe">
          <MobileNavItem to="/rider" icon={<ClipboardList />} label="Tasks" exact />
          <MobileNavItem to="/rider/earnings" icon={<Wallet />} label="Earnings" />
          <MobileNavItem to="/rider/history" icon={<History />} label="History" />
        </nav>
      )}
    </div>
  );
}

function AdminNavItem({ to, icon, label, currentPath }: { to: string; icon: React.ReactNode; label: string; currentPath: string }) {
  const tabName = new URLSearchParams(currentPath).get('tab') || 'analytics';
  const targetTab = new URLSearchParams(to.split('?')[1]).get('tab');
  const isActive = tabName === targetTab;
  return (
    <Link to={to} className={cn("flex flex-col items-center justify-center w-full h-full space-y-0.5 sm:space-y-1 text-[10px] sm:text-xs font-medium transition-colors", isActive ? "text-primary" : "text-gray-500 hover:text-gray-900 dark:hover:text-gray-300")}>
      <div className="w-4 h-4 sm:w-5 sm:h-5">{icon}</div>
      <span className="hidden min-[320px]:block">{label}</span>
    </Link>
  );
}

function MobileNavItem({ to, icon, label, exact }: { to: string; icon: React.ReactNode; label: string; exact?: boolean }) {
  return (
    <NavLink to={to} end={exact} className={({ isActive }) => cn("flex flex-col items-center justify-center w-full h-full space-y-0.5 sm:space-y-1 text-[10px] sm:text-xs font-medium transition-colors", isActive ? "text-primary" : "text-gray-500 hover:text-gray-900 dark:hover:text-gray-300")}>
      <div className="w-4 h-4 sm:w-5 sm:h-5">{icon}</div>
      <span className="hidden min-[320px]:block">{label}</span>
    </NavLink>
  );
}