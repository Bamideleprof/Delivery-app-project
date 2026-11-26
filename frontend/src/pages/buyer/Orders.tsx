import { useQuery } from '@tanstack/react-query';
import { getMyOrders } from '@/api/orders';
import { OrderCard } from '@/components/order/OrderCard';
import { Card } from '@/components/ui/Card';
import { Loader2, ClipboardList } from 'lucide-react';
import type { Order } from '@/types/order';

export function BuyerOrders() {
  const { data: orders = [], isLoading } = useQuery<Order[]>({
    queryKey: ['orders', 'buyer'],
    queryFn: getMyOrders,
  });

  if (isLoading) {
    return (
      <div className="p-10 flex justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-4 md:px-8 py-8 space-y-6">
      <div className="flex items-center gap-2">
        <ClipboardList className="w-6 h-6 text-primary" />
        <h1 className="text-2xl font-bold">All Orders</h1>
      </div>

      {orders.length === 0 ? (
        <Card className="text-center py-12 text-gray-500">
          You haven't placed any orders yet.
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {orders.map((order) => (
            <OrderCard key={order.id} order={order} />
          ))}
        </div>
      )}
    </div>
  );
}