import { Link } from 'react-router-dom';
import { Package, ArrowRight } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { useAuth } from '@/hooks/useAuth';
import { dashboardForRole } from '@/components/auth/ProtectedRoute';

export function Landing() {
  const { user } = useAuth();
  const dashboardPath = user ? dashboardForRole(user.role) : null;

  return (
    <div className="min-h-screen bg-white dark:bg-zinc-950 flex flex-col">
      <header className="px-6 py-5 flex items-center justify-between max-w-7xl w-full mx-auto">
        <div className="flex items-center gap-2 font-bold text-lg text-gray-900 dark:text-gray-50">
          <span className="inline-flex items-center justify-center w-9 h-9 bg-primary text-white rounded-lg shadow-sm">
            <Package className="w-5 h-5" strokeWidth={2.5} />
          </span>
          Delivery
        </div>
        <div className="flex items-center gap-2">
          {dashboardPath ? (
            <Link to={dashboardPath}>
              <Button size="sm">Go to dashboard</Button>
            </Link>
          ) : (
            <>
              <Link to="/login">
                <Button variant="ghost" size="sm">
                  Sign in
                </Button>
              </Link>
              <Link to="/signup">
                <Button size="sm">Get started</Button>
              </Link>
            </>
          )}
        </div>
      </header>

      <main className="flex-1 flex items-center justify-center px-6">
        <div className="max-w-3xl text-center py-24">
          <h1 className="text-4xl md:text-6xl font-bold text-gray-900 dark:text-gray-50 leading-tight mb-6">
            Fast motorcycle delivery
            <span className="block text-primary">in Ekiti State</span>
          </h1>
          <p className="text-lg md:text-xl text-gray-600 dark:text-gray-400 mb-10 max-w-xl mx-auto">
            Send parcels across town in under an hour. Or earn as a rider on your own schedule.
          </p>
          <div className="flex flex-col sm:flex-row gap-3 justify-center">
            <Link to="/signup">
              <Button size="lg">
                Send a delivery
                <ArrowRight className="w-4 h-4" />
              </Button>
            </Link>
            <Link to="/signup">
              <Button variant="outline" size="lg">
                Become a rider
              </Button>
            </Link>
          </div>
        </div>
      </main>
    </div>
  );
}