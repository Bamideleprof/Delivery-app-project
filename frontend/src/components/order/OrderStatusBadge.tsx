import { Badge, type BadgeColor } from '@/components/ui/Badge';
import type { OrderStatus } from '@/types/order';

const statusMap: Record<OrderStatus, { label: string; color: BadgeColor }> = {
  requested: { label: 'Requested', color: 'amber' },
  negotiating: { label: 'Negotiating', color: 'blue' },
  agreed: { label: 'Agreed', color: 'indigo' },
  paid: { label: 'Paid', color: 'purple' },
  picked_up: { label: 'Picked Up', color: 'orange' },
  in_transit: { label: 'In Transit', color: 'orange' },
  delivered: { label: 'Delivered', color: 'green' },
  completed: { label: 'Completed', color: 'green' },
  disputed: { label: 'Under Review', color: 'red' }, // <-- ADDED
  cancelled: { label: 'Cancelled', color: 'gray' },
  failed: { label: 'Failed', color: 'red' },
  expired: { label: 'Expired', color: 'gray' },
  refunded: { label: 'Refunded', color: 'gray' },
};

export function OrderStatusBadge({ status }: { status: OrderStatus }) {
  const config = statusMap[status] || { label: status, color: 'gray' };
  return <Badge color={config.color}>{config.label}</Badge>;
}