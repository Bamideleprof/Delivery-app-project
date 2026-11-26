import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { format } from 'date-fns';
import { toast } from 'sonner';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Modal } from '@/components/ui/Modal';
import { OrderStatusBadge } from '@/components/order/OrderStatusBadge';
import { LiveMap } from '@/components/order/LiveMap';
import { getOrder, cancelOrder, disputeOrder, confirmOrder, acceptPrice, payOrder, rateRider } from '@/api/orders';
import { extractErrorMessage, apiClient } from '@/api/client'; // ✅ Added apiClient
import type { Order } from '@/types/order';
import { ChevronLeft, MapPin, Navigation, Package, AlertTriangle, XCircle, CheckCircle2, CreditCard, Star, Clock, QrCode } from 'lucide-react';
import { ChatPanel } from '@/components/order/ChatPanel';
import { OrderTimeline } from '@/components/order/OrderTimeline';
import { useQuery } from '@tanstack/react-query';
import { QRCodeSVG } from 'qrcode.react';

export function OrderDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  
  const [order, setOrder] = useState<Order | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

  const [showDisputeModal, setShowDisputeModal] = useState(false);
  const [disputeReason, setDisputeReason] = useState('');
  const [showCancelModal, setShowCancelModal] = useState(false);

  const [rating, setRating] = useState(0);
  const [hasRated, setHasRated] = useState(false);
  const [isSubmittingRating, setIsSubmittingRating] = useState(false);

  const [qrToken, setQrToken] = useState<string | null>(null);
  const [loadingQr, setLoadingQr] = useState(false);

  const fetchQRToken = async () => {
    if (!order) return;
    setLoadingQr(true);
    try {
      const { data } = await apiClient.get(`/orders/${order.id}/delivery-qr`);
      setQrToken(data.token);
    } catch (err) {
      toast.error(extractErrorMessage(err));
    } finally {
      setLoadingQr(false);
    }
  };

  useEffect(() => {
    if (!id) return;
    getOrder(id)
      .then((data) => {
        setOrder(data);
        setHasRated(data.is_rated);
      })
      .catch(() => setError('Order not found'))
      .finally(() => setLoading(false));
  }, [id]);

  // ✅ FIXED: Moved useQuery AFTER the loading checks, using order?.id
  const { data: etaData } = useQuery({
    queryKey: ['order-eta', order?.id],
    queryFn: async () => {
      const { data } = await apiClient.get(`/orders/${order?.id}/eta`);
      return data;
    },
    enabled: !!order && (order.status === 'picked_up' || order.status === 'in_transit'),
    refetchInterval: 60000, // Update every minute
  });

  const handleCancel = async () => {
    if (!id) return;
    try {
      setActionLoading(true);
      const updated = await cancelOrder(id, 'Cancelled by customer via app');
      setOrder(updated);
      setShowCancelModal(false);
      toast.success('Order cancelled successfully');
    } catch (err) { 
      toast.error(extractErrorMessage(err)); 
    } finally { setActionLoading(false); }
  };

  const handleDisputeSubmit = async () => {
    if (!id || !disputeReason.trim()) return;
    try {
      setActionLoading(true);
      const updated = await disputeOrder(id, disputeReason);
      setOrder(updated);
      setShowDisputeModal(false);
      setDisputeReason('');
      toast.success('Issue reported. Support will review it.');
    } catch (err) { 
      toast.error(extractErrorMessage(err)); 
    } finally { setActionLoading(false); }
  };

  const handleConfirm = async () => {
    if (!id) return;
    try {
      setActionLoading(true);
      const updated = await confirmOrder(id);
      setOrder(updated);
      toast.success('Delivery confirmed!');
    } catch (err) { 
      toast.error(extractErrorMessage(err)); 
    } finally { setActionLoading(false); }
  };

  const handlePay = async () => {
    if (!id) return;
    try {
      setActionLoading(true);
      await acceptPrice(id);
      const updated = await payOrder(id);
      setOrder(updated);
      toast.success('Payment successful!');
    } catch (err) { 
      toast.error(extractErrorMessage(err)); 
    } finally { setActionLoading(false); }
  };

  const submitRating = async () => {
    if (!id || rating === 0) return;
    try {
      setIsSubmittingRating(true);
      await rateRider(id, rating);
      setHasRated(true);
      toast.success('Thank you for your feedback!');
    } catch (err: any) { 
      const msg = extractErrorMessage(err);
      if (msg.includes('already rated')) {
        setHasRated(true);
      } else {
        toast.error(msg); 
      }
    } finally {
      setIsSubmittingRating(false);
    }
  };

  if (loading) return <div className="p-10 text-center">Loading order...</div>;
  if (error || !order) return <div className="p-10 text-center text-red-500">{error || 'Order not found'}</div>;

  const canCancel = ['requested', 'negotiating', 'agreed'].includes(order.status);
  const canPay = ['negotiating', 'agreed'].includes(order.status);
  const canDispute = ['paid', 'picked_up', 'in_transit', 'disputed'].includes(order.status);
  const canConfirm = order.status === 'in_transit' && order.rider_marked_arrived_at;
  const canRate = ['delivered', 'completed'].includes(order.status);
  
  return (
    <div className="max-w-3xl mx-auto px-4 py-8 space-y-6 relative">
      <button onClick={() => navigate('/buyer')} className="flex items-center text-sm text-gray-500 hover:text-primary transition-colors">
        <ChevronLeft className="w-4 h-4 mr-1" /> Back to Dashboard
      </button>

      <div className="flex flex-col md:flex-row items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-3">
            Order {order.order_code}
            <OrderStatusBadge status={order.status} />
          </h1>
          {etaData?.eta_minutes && (
           <div className="flex items-center gap-2 bg-primary/10 text-primary px-3 py-1.5 rounded-full font-semibold text-sm mt-2 w-fit">
             <Clock className="w-4 h-4" />
             Arriving in ~{etaData.eta_minutes} mins
           </div>
          )}
          <p className="text-sm text-gray-500 mt-2">Created {format(new Date(order.created_at), 'MMM d, yyyy • h:mm a')}</p>
        </div>
        <p className="text-2xl font-bold">₦{Number(order.proposed_price).toLocaleString()}</p>
      </div>

      {/* ✅ Kept only one Timeline here */}
      <OrderTimeline currentStatus={order.status} />

      {/* ✅ Add this here */}
      {etaData?.eta_minutes && etaData.eta_minutes <= 10 && order.status === 'in_transit' && (
        <div className="bg-green-50 border border-green-200 text-green-800 px-4 py-3 rounded-xl flex items-center gap-3 shadow-sm animate-pulse mt-4">
          <Navigation className="w-5 h-5 text-green-600 shrink-0" />
          <div>
            <p className="font-bold">Your rider is nearby!</p>
            <p className="text-sm">They are estimated to arrive in {etaData.eta_minutes} minutes. Please be ready to receive your package.</p>
          </div>
        </div>
      )}

      {['paid', 'picked_up', 'in_transit'].includes(order.status) && (
        <div className="space-y-2">
          <h3 className="font-semibold text-lg flex items-center gap-2">
            <Navigation className="w-5 h-5 text-primary" /> Track Rider
          </h3>
          <LiveMap orderId={order.id} isRider={false} />
        </div>
      )}

      <Card className="space-y-6">
        <div className="flex gap-4">
          <div className="flex flex-col items-center pt-1.5">
            <MapPin className="w-5 h-5 text-primary" />
            <div className="w-0.5 h-10 bg-gray-200 dark:bg-zinc-700 my-1" />
            <Navigation className="w-5 h-5 text-green-500" />
          </div>
          <div className="space-y-6 flex-1">
            <div>
              <p className="text-xs text-gray-500 uppercase tracking-wider font-semibold">Pickup</p>
              <p className="font-medium">{order.pickup_address}</p>
            </div>
            <div>
              <p className="text-xs text-gray-500 uppercase tracking-wider font-semibold">Dropoff</p>
              <p className="font-medium">{order.dropoff_address}</p>
              <p className="text-sm text-gray-500">{order.recipient_name} • {order.recipient_phone}</p>
            </div>
          </div>
        </div>
        <div className="pt-6 border-t border-gray-100 dark:border-zinc-800 flex items-start gap-3">
          <Package className="w-5 h-5 text-gray-400" />
          <div>
            <p className="font-medium">{order.item_description}</p>
            <p className="text-sm text-gray-500 capitalize">{order.item_size} size</p>
          </div>
        </div>
      </Card>

      <div className="space-y-2 mt-6">
        {/* ✅ Changed to Rider since this is buyer's view */}
        <h3 className="font-semibold text-lg">Chat with Rider</h3>
        <ChatPanel orderId={order.id} />
      </div>
      
      {canRate && !hasRated && (
        <Card className="text-center py-6 bg-primary-light/30 border-primary/20">
          <h3 className="font-bold text-lg mb-1">How was your delivery?</h3>
          <p className="text-sm text-gray-500 mb-4">Rate your rider to help us improve.</p>
          <div className="flex justify-center gap-2 mb-4">
            {[1, 2, 3, 4, 5].map((star) => (
              <button
                key={star}
                onClick={() => {
                  if (rating === star) {
                    setRating(0);
                  } else {
                    setRating(star);
                  }
                }}
                className="p-1 transition-transform hover:scale-110"
               >
                <Star 
                  className={`w-10 h-10 ${
                    star <= (rating) 
                      ? 'fill-primary text-primary' 
                      : 'text-gray-300 dark:text-zinc-600'
                  }`} 
                />
              </button>
            ))}
          </div>
          {rating > 0 && (
            <Button onClick={submitRating} loading={isSubmittingRating} className="mx-auto px-8">
              Submit Rating
            </Button>
          )}
        </Card>
      )}

      {canRate && hasRated && (
        <div className="text-center text-green-600 font-medium my-4 bg-green-50 p-4 rounded-xl border border-green-100">
          ✓ Thanks for rating your rider!
        </div>
      )}

      <div className="flex flex-col-reverse sm:flex-row gap-3 justify-end mt-4">
        {canPay && (
          <Button variant="primary" size="lg" onClick={handlePay} loading={actionLoading} className="w-full sm:w-auto shadow-lg shadow-primary/20">
            <CreditCard className="w-5 h-5 mr-2" /> Accept & Pay ₦{Number(order.proposed_price).toLocaleString()}
          </Button>
        )}
        {canConfirm && (
          <Button variant="success" size="lg" onClick={handleConfirm} loading={actionLoading} className="w-full sm:w-auto shadow-lg shadow-success/20">
            <CheckCircle2 className="w-5 h-5 mr-2" /> Confirm Received
          </Button>
        )}
        {canCancel && (
          <Button variant="outline" onClick={() => setShowCancelModal(true)} loading={actionLoading} className="gap-2">
            <XCircle className="w-4 h-4" /> Cancel Order
          </Button>
        )}
        {canDispute && (
          <Button variant="danger" onClick={() => setShowDisputeModal(true)} loading={actionLoading} className="gap-2">
            <AlertTriangle className="w-4 h-4" /> {order.status === 'disputed' ? 'Add Info to Dispute' : 'Report Issue'}
          </Button>
        )}
      </div>

      <Modal isOpen={showCancelModal} onClose={() => setShowCancelModal(false)} title="Cancel Order?">
        <p className="text-gray-500 mb-6">Are you sure you want to cancel this delivery? This action cannot be undone.</p>
        <div className="flex gap-3">
          <Button variant="outline" className="flex-1" onClick={() => setShowCancelModal(false)}>Keep Order</Button>
          <Button variant="danger" className="flex-1" onClick={handleCancel} loading={actionLoading}>Yes, Cancel</Button>
        </div>
      </Modal>

      {/* ✅ QR / PIN Delivery Confirmation Card */}
      {order.status === 'in_transit' && !order.rider_marked_arrived_at && (
        <Card className="text-center py-6 border-primary/30 bg-primary/5 mt-6">
          <h3 className="font-bold text-lg mb-2 flex items-center justify-center gap-2">
            <QrCode className="w-5 h-5 text-primary" /> Secure Delivery Confirmation
          </h3>
          <p className="text-sm text-gray-500 mb-4">
            Optional: Show this QR code to the rider, or read out the 6-digit code.
          </p>
          
          {qrToken ? (
            <div className="flex flex-col items-center gap-4">
              <div className="bg-white p-4 inline-block rounded-xl shadow-sm border border-gray-100">
                <QRCodeSVG value={qrToken} size={180} />
              </div>
              <div className="bg-white px-6 py-3 rounded-xl shadow-sm border border-gray-100 mt-2">
                <p className="text-xs text-gray-500 uppercase font-semibold tracking-wider mb-1">Manual Code</p>
                <p className="text-3xl font-mono font-bold tracking-[0.2em] text-gray-900">{qrToken}</p>
              </div>
            </div>
          ) : (
            <Button onClick={fetchQRToken} loading={loadingQr} className="mt-2">
              Generate Code
            </Button>
          )}
        </Card>
      )}

      <Modal isOpen={showDisputeModal} onClose={() => setShowDisputeModal(false)} title="Report an Issue">
        <p className="text-sm text-gray-500 mb-4">Describe what went wrong. Support will review it.</p>
        <textarea 
          value={disputeReason} 
          onChange={(e) => setDisputeReason(e.target.value)} 
          placeholder="e.g., Rider never arrived..." 
          className="w-full px-3.5 py-2.5 rounded-btn bg-white dark:bg-zinc-900 border border-gray-300 dark:border-zinc-700 min-h-25 resize-none mb-6" 
        />
        <div className="flex gap-3">
          <Button variant="outline" className="flex-1" onClick={() => setShowDisputeModal(false)}>Cancel</Button>
          <Button variant="danger" className="flex-1" onClick={handleDisputeSubmit} loading={actionLoading} disabled={disputeReason.trim().length < 5}>Submit Report</Button>
        </div>
      </Modal>
    </div>
  );
}