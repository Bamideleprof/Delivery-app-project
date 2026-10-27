import { Badge, type BadgeColor } from '@/components/ui/Badge';
import type { OrderStatus } from '@/types/order';
import { 
  Clock, 
  Search, 
  Handshake, 
  CreditCard, 
  Package, 
  Truck, 
  CheckCircle2, 
  AlertTriangle, 
  Ban, 
  XCircle,
  RotateCcw,
  Info
} from 'lucide-react';

const statusMap: Record<OrderStatus, { label: string; color: BadgeColor; icon: any }> = {
  requested: { label: 'Requested', color: 'amber', icon: Clock },
  negotiating: { label: 'Negotiating', color: 'blue', icon: Search },
  agreed: { label: 'Agreed', color: 'indigo', icon: Handshake },
  paid: { label: 'Paid', color: 'purple', icon: CreditCard },
  picked_up: { label: 'Picked Up', color: 'orange', icon: Package },
  in_transit: { label: 'In Transit', color: 'orange', icon: Truck },
  delivered: { label: 'Delivered', color: 'green', icon: CheckCircle2 },
  completed: { label: 'Completed', color: 'green', icon: CheckCircle2 },
  disputed: { label: 'Under Review', color: 'red', icon: AlertTriangle },
  cancelled: { label: 'Cancelled', color: 'gray', icon: Ban },
  failed: { label: 'Failed', color: 'red', icon: XCircle },
  expired: { label: 'Expired', color: 'gray', icon: Clock },
  refunded: { label: 'Refunded', color: 'gray', icon: RotateCcw },
};

export function OrderStatusBadge({ status }: { status: OrderStatus }) {
  const config = statusMap[status] || { label: status, color: 'gray', icon: Info };
  const Icon = config.icon;
  
  return (
    <Badge color={config.color}>
      <div className="flex items-center gap-1.5">
        <Icon className="w-3.5 h-3.5" />
        {config.label}
      </div>
    </Badge>
  );
}