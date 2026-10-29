import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Modal } from '@/components/ui/Modal';
import { OrderStatusBadge } from '@/components/order/OrderStatusBadge';
import { LiveMap } from '@/components/order/LiveMap';
import { ChatPanel } from '@/components/order/ChatPanel'; // <-- IMPORTED HERE
import { getOrder, markPickedUp, markInTransit, markArrived, disputeOrder } from '@/api/orders';
import { extractErrorMessage } from '@/api/client';
import type { Order } from '@/types/order';
import { ChevronLeft, MapPin, Navigation, Package, AlertTriangle, Hourglass } from 'lucide-react';

export function ActiveDelivery() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [order, setOrder] = useState<Order | null>(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);

  const [showDisputeModal, setShowDisputeModal] = useState(false);
  const [disputeReason, setDisputeReason] = useState('');

  const loadOrder = () => {
    if (!id) return;
    getOrder(id).then(setOrder).catch(console.error).finally(() => setLoading(false));
  };

  useEffect(() => { loadOrder(); }, [id]);

  const handleAction = async (actionFn: (id: string) => Promise<Order>, successMsg: string) => {
    if (!id) return;
    try {
      setActionLoading(true);
      const updated = await actionFn(id);
      setOrder(updated);
      toast.success(successMsg);
    } catch (err) {
      toast.error(extractErrorMessage(err));
    } finally {
      setActionLoading(false);
    }
  };

  const handleRiderDisputeSubmit = async () => {
    if (!id || !disputeReason) return;
    try {
      setActionLoading(true);
      const updated = await disputeOrder(id, `RIDER: ${disputeReason}`);
      setOrder(updated);
      setShowDisputeModal(false);
      toast.success('Issue reported to Admin');
    } catch (err) { 
      toast.error(extractErrorMessage(err)); 
    } finally { 
      setActionLoading(false); 
    }
  };

  if (loading) return <div className="p-10 text-center">Loading...</div>;
  if (!order) return <div className="p-10 text-center text-red-500">Order not found</div>;

  return (
    <div className="max-w-3xl mx-auto px-4 py-8 space-y-6">
      <button onClick={() => navigate('/rider')} className="flex items-center text-sm text-gray-500 hover:text-primary">
        <ChevronLeft className="w-4 h-4 mr-1" /> Back to Dashboard
      </button>

      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-3">
            {order.order_code}
            <OrderStatusBadge status={order.status} />
          </h1>
        </div>
        <p className="text-xl font-bold text-primary">₦{Number(order.agreed_price || order.proposed_price).toLocaleString()}</p>
      </div>

      <LiveMap orderId={order.id} isRider={true} />

      <Card className="space-y-4">
        <div className="flex gap-3">
          <MapPin className="w-5 h-5 text-primary shrink-0 mt-0.5" />
          <div>
            <p className="text-xs text-gray-500 font-semibold uppercase">Pickup</p>
            <p className="font-medium">{order.pickup_address}</p>
          </div>
        </div>
        <div className="flex gap-3">
          <Navigation className="w-5 h-5 text-green-500 shrink-0 mt-0.5" />
          <div>
            <p className="text-xs text-gray-500 font-semibold uppercase">Dropoff</p>
            <p className="font-medium">{order.dropoff_address}</p>
            <p className="text-sm text-gray-500">{order.recipient_name} • {order.recipient_phone}</p>
          </div>
        </div>
        <div className="flex gap-3 pt-2 border-t dark:border-zinc-800">
          <Package className="w-5 h-5 text-gray-400 shrink-0" />
          <p className="text-sm">{order.item_description}</p>
        </div>
      </Card>

      {/* CHAT PANEL ADDED HERE */}
      <div className="space-y-2 mt-6">
        <h3 className="font-semibold text-lg">Chat with Customer</h3>
        <ChatPanel orderId={order.id} />
      </div>

      <div className="flex flex-col gap-3 mt-6">
        {order.status === 'paid' && (
          <Button className="w-full" size="lg" onClick={() => handleAction(markPickedUp, 'Marked as Picked Up')} loading={actionLoading}>
            Mark Picked Up
          </Button>
        )}
        {order.status === 'picked_up' && (
          <Button className="w-full" size="lg" onClick={() => handleAction(markInTransit, 'Transit Started')} loading={actionLoading}>
            Start Transit
          </Button>
        )}
        {order.status === 'in_transit' && !order.rider_marked_arrived_at && (
          <Button className="w-full" size="lg" onClick={() => handleAction(markArrived, 'Marked as Arrived')} loading={actionLoading}>
            I Have Arrived
          </Button>
        )}
        
        {order.rider_marked_arrived_at && (
          <div className="w-full flex items-center justify-center gap-2 p-4 bg-primary-light text-primary rounded-card font-medium">
            <Hourglass className="w-5 h-5 animate-pulse" />
            Waiting for buyer to confirm receipt...
          </div>
        )}
        
        {['paid', 'picked_up', 'in_transit', 'disputed'].includes(order.status) && (
          <Button variant="danger" className="w-full mt-2" onClick={() => setShowDisputeModal(true)} loading={actionLoading}>
            <AlertTriangle className="w-4 h-4 mr-2" /> {order.status === 'disputed' ? 'Add Info to Dispute' : 'Report a Problem'}
          </Button>
        )}
      </div>

      <Modal isOpen={showDisputeModal} onClose={() => setShowDisputeModal(false)} title="Report an Issue">
        <p className="text-sm text-gray-500 mb-4">What happened? (e.g., Flat tire, customer not answering)</p>
        <textarea value={disputeReason} onChange={(e) => setDisputeReason(e.target.value)} className="w-full px-3.5 py-2.5 rounded-btn border border-gray-300 dark:border-zinc-700 min-h-[80px] resize-none mb-4" placeholder="Describe the issue..." />
        <div className="flex gap-3">
          <Button variant="outline" className="flex-1" onClick={() => setShowDisputeModal(false)}>Cancel</Button>
          <Button variant="danger" className="flex-1" onClick={handleRiderDisputeSubmit} loading={actionLoading} disabled={disputeReason.length < 5}>Submit Report</Button>
        </div>
      </Modal>
    </div>
  );
}