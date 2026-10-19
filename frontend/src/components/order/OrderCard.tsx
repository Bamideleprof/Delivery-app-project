import { Link } from 'react-router-dom';
import { format } from 'date-fns';
import { Card } from '@/components/ui/Card';
import { OrderStatusBadge } from './OrderStatusBadge';
import type { Order } from '@/types/order';
import { MapPin, Navigation } from 'lucide-react';

export function OrderCard({ order }: { order: Order }) {
  return (
    <Card className="hover:shadow-md transition-shadow">
      <div className="flex justify-between items-start mb-4">
        <div>
          <p className="font-bold text-lg">{order.order_code}</p>
          <p className="text-xs text-gray-500">{format(new Date(order.created_at), 'MMM d, h:mm a')}</p>
        </div>
        <OrderStatusBadge status={order.status} />
      </div>

      <div className="space-y-2 text-sm mb-4">
        <div className="flex items-start gap-2 text-gray-600 dark:text-gray-400">
          <MapPin className="w-4 h-4 mt-0.5 shrink-0" />
          <span className="line-clamp-1">{order.pickup_address}</span>
        </div>
        <div className="flex items-start gap-2 text-gray-600 dark:text-gray-400">
          <Navigation className="w-4 h-4 mt-0.5 shrink-0" />
          <span className="line-clamp-1">{order.dropoff_address}</span>
        </div>
      </div>

      <div className="flex justify-between items-center border-t border-gray-100 dark:border-zinc-800 pt-4">
        <span className="font-semibold">₦{Number(order.proposed_price).toLocaleString()}</span>
        <Link to={`/buyer/orders/${order.id}`} className="text-primary text-sm font-medium hover:underline">
          View details &rarr;
        </Link>
      </div>
    </Card>
  );
}