import { useEffect, useState } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { toast } from 'sonner';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Modal } from '@/components/ui/Modal';
import { Badge } from '@/components/ui/Badge';
import { OrderStatusBadge } from '@/components/order/OrderStatusBadge';
import { getPendingRiders, approveRider, rejectRider, getAllAdminOrders, getAdminDisputes, resolveDispute } from '@/api/admin';
import type { RiderProfile } from '@/types/rider';
import type { Order } from '@/types/order';
import { format } from 'date-fns';
import { Check, X, ShieldAlert, UserCheck, Package } from 'lucide-react';
import { cn } from '@/lib/cn';

type Tab = 'riders' | 'orders' | 'disputes';

export function AdminDashboard() {
  const { user, logout } = useAuth();
  const [activeTab, setActiveTab] = useState<Tab>('riders');
  
  const [riders, setRiders] = useState<RiderProfile[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [disputes, setDisputes] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);

  // Modal State
  const [modalType, setModalType] = useState<'reject_rider' | 'resolve_dispute' | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [actionType, setActionType] = useState<'refund_buyer' | 'pay_rider' | null>(null);
  const [reasonText, setReasonText] = useState('');
  const [actionLoading, setActionLoading] = useState(false);

  const loadData = async () => {
    try {
      setLoading(true);
      if (activeTab === 'riders') setRiders(await getPendingRiders());
      else if (activeTab === 'orders') setOrders((await getAllAdminOrders()).items);
      else if (activeTab === 'disputes') setDisputes((await getAdminDisputes()).items);
    } catch (err) { toast.error('Failed to load data'); } 
    finally { setLoading(false); }
  };

  useEffect(() => { loadData(); }, [activeTab]);

  const handleApprove = async (id: string) => {
    try {
      await approveRider(id);
      toast.success('Rider approved!');
      loadData();
    } catch (err) { toast.error('Failed to approve rider'); }
  };

  const handleRejectSubmit = async () => {
    if (!selectedId || !reasonText) return;
    try {
      setActionLoading(true);
      await rejectRider(selectedId, reasonText);
      toast.success('Rider rejected');
      setModalType(null);
      setReasonText('');
      loadData();
    } catch (err) { toast.error('Failed to reject rider'); } 
    finally { setActionLoading(false); }
  };

  const handleResolveSubmit = async () => {
    if (!selectedId || !actionType || !reasonText) return;
    try {
      setActionLoading(true);
      await resolveDispute(selectedId, actionType, reasonText);
      toast.success(`Dispute resolved: ${actionType === 'refund_buyer' ? 'Buyer Refunded' : 'Rider Paid'}`);
      setModalType(null);
      setReasonText('');
      loadData();
    } catch (err) { toast.error('Failed to resolve dispute'); } 
    finally { setActionLoading(false); }
  };

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold">Admin Control Panel</h1>
          <p className="text-sm text-gray-500 mt-1">{user?.full_name}</p>
        </div>
        <Button variant="outline" size="sm" onClick={logout}>Log out</Button>
      </div>

      <div className="flex gap-2 overflow-x-auto pb-2 border-b border-gray-200 dark:border-zinc-800">
        <TabButton active={activeTab === 'riders'} onClick={() => setActiveTab('riders')} icon={<UserCheck className="w-4 h-4" />} label="Pending Riders" />
        <TabButton active={activeTab === 'orders'} onClick={() => setActiveTab('orders')} icon={<Package className="w-4 h-4" />} label="All Orders" />
        <TabButton active={activeTab === 'disputes'} onClick={() => setActiveTab('disputes')} icon={<ShieldAlert className="w-4 h-4" />} label="Disputes" />
      </div>

      {loading ? (
        <div className="text-center py-10 text-gray-500">Loading...</div>
      ) : (
        <>
          {activeTab === 'riders' && (
            <div className="grid gap-4 md:grid-cols-2">
              {riders.length === 0 ? <p className="text-gray-500">No pending rider applications.</p> : riders.map(r => (
                <Card key={r.id} className="space-y-4">
                  <div className="flex justify-between">
                    <div>
                      <h3 className="font-bold">{r.bike_plate_number}</h3>
                      <p className="text-xs text-gray-500">ID: {r.id_number}</p>
                    </div>
                    <Badge color="amber">Pending</Badge>
                  </div>
                  <div className="flex gap-2 pt-2 border-t dark:border-zinc-800">
                    <Button variant="success" size="sm" className="flex-1" onClick={() => handleApprove(r.id)}>
                      <Check className="w-4 h-4 mr-1" /> Approve
                    </Button>
                    <Button variant="danger" size="sm" className="flex-1" onClick={() => { setSelectedId(r.id); setModalType('reject_rider'); }}>
                      <X className="w-4 h-4 mr-1" /> Reject
                    </Button>
                  </div>
                </Card>
              ))}
            </div>
          )}

          {activeTab === 'orders' && (
            <div className="space-y-3">
              {orders.map(o => (
                <Card key={o.id} className="flex items-center justify-between p-4">
                  <div>
                    <p className="font-bold">{o.order_code}</p>
                    <p className="text-xs text-gray-500">{format(new Date(o.created_at), 'MMM d, h:mm a')}</p>
                  </div>
                  <div className="text-right">
                    <OrderStatusBadge status={o.status} />
                    <p className="font-semibold mt-1">₦{Number(o.proposed_price).toLocaleString()}</p>
                  </div>
                </Card>
              ))}
            </div>
          )}

          {activeTab === 'disputes' && (
            <div className="space-y-4">
              {disputes.length === 0 ? <p className="text-gray-500">No open disputes.</p> : disputes.map(o => (
                <Card key={o.id} className="border-red-200 dark:border-red-900 space-y-3 shadow-sm">
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="font-bold text-red-600">{o.order_code}</p>
                      <p className="text-sm text-gray-500">{format(new Date(o.created_at), 'MMM d, yyyy • h:mm a')}</p>
                    </div>
                    <OrderStatusBadge status={o.status} />
                  </div>
                  <div className="bg-red-50 dark:bg-red-950/30 p-3 rounded-lg text-sm">
                    <p className="font-semibold text-red-800 dark:text-red-300 mb-1">Reason Reported:</p>
                    <p className="text-red-700 dark:text-red-400">{o.dispute_reason}</p>
                  </div>
                  <div className="flex gap-2 mt-3 pt-3 border-t border-red-200 dark:border-red-900/50">
                    <Button variant="outline" size="sm" className="flex-1 text-red-600 border-red-200 hover:bg-red-50" onClick={() => { setSelectedId(o.id); setActionType('refund_buyer'); setModalType('resolve_dispute'); }}>
                      Refund Buyer
                    </Button>
                    <Button variant="outline" size="sm" className="flex-1 text-green-600 border-green-200 hover:bg-green-50" onClick={() => { setSelectedId(o.id); setActionType('pay_rider'); setModalType('resolve_dispute'); }}>
                      Pay Rider
                    </Button>
                  </div>
                </Card>
              ))}
            </div>
          )}
        </>
      )}

      {/* MODALS */}
      <Modal isOpen={modalType === 'reject_rider'} onClose={() => setModalType(null)} title="Reject Rider">
        <p className="text-sm text-gray-500 mb-4">Provide a reason for rejecting this application.</p>
        <textarea value={reasonText} onChange={(e) => setReasonText(e.target.value)} className="w-full px-3.5 py-2.5 rounded-btn border border-gray-300 dark:border-zinc-700 min-h-[80px] resize-none mb-4" placeholder="e.g., Blurry ID photo..." />
        <div className="flex gap-3">
          <Button variant="outline" className="flex-1" onClick={() => setModalType(null)}>Cancel</Button>
          <Button variant="danger" className="flex-1" onClick={handleRejectSubmit} loading={actionLoading} disabled={reasonText.length < 3}>Reject</Button>
        </div>
      </Modal>

      <Modal isOpen={modalType === 'resolve_dispute'} onClose={() => setModalType(null)} title={`Resolve: ${actionType === 'refund_buyer' ? 'Refund Buyer' : 'Pay Rider'}`}>
        <p className="text-sm text-gray-500 mb-4">Provide notes explaining your decision (stored for the record).</p>
        <textarea value={reasonText} onChange={(e) => setReasonText(e.target.value)} className="w-full px-3.5 py-2.5 rounded-btn border border-gray-300 dark:border-zinc-700 min-h-[80px] resize-none mb-4" placeholder="e.g., GPS shows rider was at location..." />
        <div className="flex gap-3">
          <Button variant="outline" className="flex-1" onClick={() => setModalType(null)}>Cancel</Button>
          <Button variant="primary" className="flex-1" onClick={handleResolveSubmit} loading={actionLoading} disabled={reasonText.length < 3}>Submit Decision</Button>
        </div>
      </Modal>
    </div>
  );
}

function TabButton({ active, onClick, icon, label }: { active: boolean, onClick: () => void, icon: React.ReactNode, label: string }) {
  return (
    <button onClick={onClick} className={cn("flex items-center gap-2 px-4 py-2.5 text-sm font-medium rounded-t-lg transition-colors border-b-2", active ? "border-primary text-primary bg-primary/5" : "border-transparent text-gray-500 hover:text-gray-700 dark:hover:text-gray-300")}>
      {icon} {label}
    </button>
  );
}