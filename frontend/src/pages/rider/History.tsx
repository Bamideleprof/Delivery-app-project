import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { getRiderOrders } from '@/api/orders';
import { Card } from '@/components/ui/Card';
import { OrderStatusBadge } from '@/components/order/OrderStatusBadge';
import { format } from 'date-fns';
import { Loader2, History } from 'lucide-react';
import type { Order } from '@/types/order';

export function RiderHistory() {
  const { data: orders = [], isLoading } = useQuery<Order[]>({
    queryKey: ['rider-orders'],
    queryFn: getRiderOrders,
  });

  const past = orders.filter((o) =>
    ['delivered', 'completed', 'cancelled', 'failed'].includes(o.status)
  );

  if (isLoading) {
    return (
      <div className="p-10 flex justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-4 md:px-8 py-8 space-y-6">
      <div className="flex items-center gap-2">
        <History className="w-6 h-6 text-primary" />
        <h1 className="text-2xl font-bold">Delivery History</h1>
      </div>

      {past.length === 0 ? (
        <p className="text-gray-500">You haven't completed any deliveries yet.</p>
      ) : (
        <div className="space-y-4">
          {past.map((o) => (
            <Link to={`/rider/orders/${o.id}`} key={o.id}>
              <Card className="p-4 hover:shadow-md transition-shadow cursor-pointer flex justify-between items-center">
                <div>
                  <p className="font-bold">{o.order_code}</p>
                  <p className="text-xs text-gray-500">
                    {format(new Date(o.created_at), 'MMM d, yyyy • h:mm a')}
                  </p>
                </div>
                <div className="text-right">
                  <OrderStatusBadge status={o.status} />
                  <p className="text-sm font-semibold mt-1">
                    ₦{Number(o.agreed_price || o.proposed_price).toLocaleString()}
                  </p>
                </div>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}