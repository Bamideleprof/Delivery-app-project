import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { getMyOrders } from '@/api/orders';
import { OrderCard } from '@/components/order/OrderCard';
import { Input } from '@/components/ui/Input';
import { Search as SearchIcon, Loader2 } from 'lucide-react';
import type { Order } from '@/types/order';

export function BuyerSearch() {
  const [query, setQuery] = useState('');
  const { data: orders = [], isLoading } = useQuery<Order[]>({
    queryKey: ['orders', 'buyer'],
    queryFn: getMyOrders,
  });

  const filtered = orders.filter((o) => {
    const q = query.toLowerCase();
    return (
      o.order_code.toLowerCase().includes(q) ||
      o.pickup_address.toLowerCase().includes(q) ||
      o.dropoff_address.toLowerCase().includes(q) ||
      (o.recipient_name || '').toLowerCase().includes(q)
    );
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
      <h1 className="text-2xl font-bold">Search Orders</h1>

      <div className="relative max-w-md">
        <SearchIcon className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
        <Input
          placeholder="Search by code, address, or recipient..."
          className="pl-10"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>

      {filtered.length === 0 ? (
        <p className="text-gray-500 py-4">No orders match your search.</p>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {filtered.map((o) => (
            <OrderCard key={o.id} order={o} />
          ))}
        </div>
      )}
    </div>
  );
}