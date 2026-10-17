import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { Package } from 'lucide-react';
import { ThemeToggle } from './ThemeToggle';

export interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="sticky top-0 z-30 bg-white/80 dark:bg-zinc-950/80 backdrop-blur-md border-b border-gray-200 dark:border-zinc-800">
        <div className="max-w-7xl mx-auto px-4 md:px-8 h-16 flex items-center justify-between gap-4">
          <Link
            to="/"
            className="flex items-center gap-2 font-bold text-lg text-gray-900 dark:text-gray-50 hover:text-primary transition-colors"
          >
            <span className="inline-flex items-center justify-center w-9 h-9 bg-primary text-white rounded-lg shadow-sm">
              <Package className="w-5 h-5" strokeWidth={2.5} />
            </span>
            <span className="hidden sm:inline">Delivery</span>
          </Link>

          <div className="flex items-center gap-3">
            <ThemeToggle />
          </div>
        </div>
      </header>

      <main className="flex-1">{children}</main>
    </div>
  );
}