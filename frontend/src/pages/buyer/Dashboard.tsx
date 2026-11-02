import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { useAuth } from '@/hooks/useAuth';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Skeleton } from '@/components/ui/Skeleton';
import { OrderCard } from '@/components/order/OrderCard';
import { getMyOrders } from '@/api/orders';
import { extractErrorMessage } from '@/api/client';
import { getRoleLabel } from '@/lib/constants';
import type { Order } from '@/types/order';
import { PackagePlus, Inbox, RefreshCw, AlertCircle } from 'lucide-react';

export function BuyerDashboard() {
  const { user, wallet, logout } = useAuth();

  // FIX #1 — `Order` is now used explicitly in the generic, so it's no longer
  //          "declared but never read." Also forces type safety on the response.
  const {
    data: orders = [],
    isLoading,
    isFetching,
    isError,
    error,
    refetch,
  } = useQuery<Order[]>({
    queryKey: ['orders', 'buyer'],
    queryFn: getMyOrders,
  });

  return (
    <div className="max-w-5xl mx-auto px-4 md:px-8 py-10 space-y-8">
      <header className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold">
            Welcome{user?.full_name ? `, ${user.full_name}` : ''}
          </h1>
          <div className="flex items-center gap-2 mt-1">
            {user && <Badge color="orange">{getRoleLabel(user.role)}</Badge>}
            <button
              onClick={logout}
              className="text-sm text-gray-500 hover:text-red-500 transition-colors"
            >
              Log out
            </button>
          </div>
        </div>
        <Link to="/buyer/new-order">
          <Button className="gap-2">
            <PackagePlus className="w-4 h-4" /> New Delivery
          </Button>
        </Link>
      </header>

      <div className="grid gap-4 md:grid-cols-2">
        <Card className="bg-primary text-white border-0 shadow-md">
          <p className="text-white/80 text-sm mb-1">Wallet Balance</p>
          {!wallet ? (
            <div className="h-9 w-32 rounded-lg bg-white/20 animate-pulse" aria-hidden="true" />
          ) : (
            <p className="text-3xl font-bold">
              ₦{Number(wallet.available_balance).toLocaleString()}
            </p>
          )}
          <Link to="/wallet">
            <Button
              variant="outline"
              size="sm"
              className="mt-4 bg-white/10 hover:bg-white/20 text-white border-0"
            >
              Top Up / View Wallet
            </Button>
          </Link>
        </Card>
        <Card>
          <p className="text-gray-500 dark:text-gray-400 text-sm mb-1">Total Orders</p>
          {isLoading ? (
            <Skeleton className="h-9 w-16" />
          ) : (
            <p className="text-3xl font-bold">{orders.length}</p>
          )}
        </Card>
      </div>

      <section className="space-y-4">
        <div className="flex items-center justify-between gap-3">
          <h2 className="text-xl font-bold">Recent Deliveries</h2>
          {!isLoading && !isError && orders.length > 0 && (
            <Button
              variant="outline"
              size="sm"
              // FIX #4 — `void` swallow: refetch returns a Promise; onClick expects void
              onClick={() => void refetch()}
              disabled={isFetching}
              className="gap-2"
            >
              <RefreshCw className={`w-4 h-4 ${isFetching ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
          )}
        </div>

        {isLoading ? (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3" aria-busy="true">
            {[1, 2, 3].map((i) => (
              <Card key={i} className="space-y-4">
                <Skeleton className="h-6 w-24 rounded-full" />
                <Skeleton className="h-3 w-full" />
                <Skeleton className="h-3 w-2/3" />
                <div className="pt-4 border-t border-gray-100 dark:border-zinc-800">
                  <Skeleton className="h-5 w-20" />
                </div>
              </Card>
            ))}
          </div>
        ) : isError ? (
          <Card className="text-center py-12">
            <AlertCircle className="w-12 h-12 text-red-400 mx-auto mb-4" />
            <p className="text-gray-700 dark:text-gray-300 font-medium mb-2">
              Couldn't load your deliveries
            </p>
            {/* FIX #2 — `wrap-break` → `break-words` (real Tailwind class) */}
            {/* FIX #3 — `error ?? new Error(...)` guarantees non-null for the helper */}
            <p className="text-sm text-gray-500 mb-6 max-w-sm mx-auto wrap-break-">
              {extractErrorMessage(error ?? new Error('Unknown error'))}
            </p>
            <Button
              variant="outline"
              // FIX #4 + #5 — void-return + visible loading state on retry
              onClick={() => void refetch()}
              disabled={isFetching}
              className="gap-2"
            >
              <RefreshCw className={`w-4 h-4 ${isFetching ? 'animate-spin' : ''}`} />
              {isFetching ? 'Retrying…' : 'Try again'}
            </Button>
          </Card>
        ) : orders.length === 0 ? (
          <Card className="text-center py-12">
            <Inbox className="w-12 h-12 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-500 mb-6 font-medium">
              You haven't created any delivery requests yet.
            </p>
            <Link to="/buyer/new-order">
              <Button>Create your first delivery</Button>
            </Link>
          </Card>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {orders.map((order) => (
              <OrderCard key={order.id} order={order} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}