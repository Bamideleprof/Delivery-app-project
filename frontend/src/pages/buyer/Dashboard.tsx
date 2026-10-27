import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge'; // Your custom badge
import { getMyOrders } from '@/api/orders';
import { OrderCard } from '@/components/order/OrderCard';
import { getRoleLabel } from '@/lib/constants';
import type { Order } from '@/types/order';
import { PackagePlus, Loader2, Inbox } from 'lucide-react';
import { Skeleton } from '@/components/ui/Skeleton';

export function BuyerDashboard() {
  const { user, wallet, logout } = useAuth();
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getMyOrders().then(setOrders).catch(console.error).finally(() => setLoading(false));
  }, []);

  return (
    <div className="max-w-5xl mx-auto px-4 md:px-8 py-10 space-y-8">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold">Welcome, {user?.full_name}</h1>
          <div className="flex items-center gap-2 mt-1">
            {user && <Badge color="orange">{getRoleLabel(user.role)}</Badge>}
            <button onClick={logout} className="text-sm text-gray-500 hover:text-red-500">Log out</button>
          </div>
        </div>
        <Link to="/buyer/new-order">
          <Button className="gap-2">
            <PackagePlus className="w-4 h-4" />
            New Delivery
          </Button>
        </Link>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card className="bg-primary text-white border-0 shadow-md">
          <p className="text-white/80 text-sm mb-1">Wallet Balance</p>
          <p className="text-3xl font-bold">₦{wallet ? Number(wallet.available_balance).toLocaleString() : '—'}</p>
          <Link to="/wallet">
            <Button variant="outline" size="sm" className="mt-4 bg-white/10 hover:bg-white/20 text-white border-0">
              Top Up / View Wallet
            </Button>
          </Link>
        </Card>
        <Card>
          <p className="text-gray-500 dark:text-gray-400 text-sm mb-1">Recent Orders</p>
          <p className="text-3xl font-bold">{orders.length}</p>
        </Card>
      </div>

      <div>
        <h2 className="text-xl font-bold mb-4">Recent Deliveries</h2>
        {loading ? (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((i) => (
              <Card key={i} className="space-y-4">
                <div className="flex justify-between items-start">
                  <div className="space-y-2">
                    <Skeleton className="h-5 w-24" />
                    <Skeleton className="h-3 w-16" />
                  </div>
                  <Skeleton className="h-6 w-16 rounded-full" />
                </div>
                <div className="space-y-2">
                  <Skeleton className="h-3 w-full" />
                  <Skeleton className="h-3 w-2/3" />
                </div>
                <div className="pt-4 border-t border-gray-100 dark:border-zinc-800 flex justify-between">
                  <Skeleton className="h-5 w-16" />
                  <Skeleton className="h-5 w-20" />
                </div>
              </Card>
            ))}
          </div>
        ) : orders.length === 0 ? (
          <Card className="text-center py-12">
            <Inbox className="w-12 h-12 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-500 mb-6 font-medium">You haven't created any delivery requests yet.</p>
            <Link to="/buyer/new-order"><Button>Create your first delivery</Button></Link>
          </Card>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {orders.map(order => <OrderCard key={order.id} order={order} />)}
          </div>
        )}
      </div>
    </div>
  );
}