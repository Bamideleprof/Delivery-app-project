import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { getRiderProfile, toggleOnline } from '@/api/riders';
import { getAvailableOrders, getRiderOrders, acceptOrder } from '@/api/orders';
import type { RiderProfile } from '@/types/rider';
import type { Order } from '@/types/order';
import { OrderStatusBadge } from '@/components/order/OrderStatusBadge';
import { Power, Navigation, Package, History } from 'lucide-react';

export function RiderDashboard() {
  const { user, wallet, logout } = useAuth();
  
  const [profile, setProfile] = useState<RiderProfile | null>(null);
  const [availableOrders, setAvailableOrders] = useState<Order[]>([]);
  const [activeOrders, setActiveOrders] = useState<Order[]>([]);
  const [completedOrders, setCompletedOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);
  const [toggleLoading, setToggleLoading] = useState(false);

  const loadData = async () => {
    try {
      const p = await getRiderProfile();
      setProfile(p);
      
      if (p.approval_status === 'approved') {
        const [available, allMyOrders] = await Promise.all([
          p.is_online ? getAvailableOrders() : Promise.resolve([]),
          getRiderOrders(),
        ]);
        
        setAvailableOrders(available);
        
        const active = allMyOrders.filter(o => ['negotiating', 'agreed', 'paid', 'picked_up', 'in_transit', 'disputed'].includes(o.status));
        const past = allMyOrders.filter(o => ['delivered', 'completed', 'cancelled', 'failed'].includes(o.status));
        
        setActiveOrders(active);
        setCompletedOrders(past);
      }
    } catch (err: any) {
      if (err.response?.status === 404) {
        setProfile(null);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
    const interval = setInterval(() => {
      if (profile?.is_online) loadData();
    }, 15000);
    return () => clearInterval(interval);
  }, [profile?.is_online]);

  const handleToggleOnline = async () => {
    if (!profile) return;
    try {
      setToggleLoading(true);
      await toggleOnline(!profile.is_online);
      await loadData();
    } catch (err) {
      alert('Failed to toggle status');
    } finally {
      setToggleLoading(false);
    }
  };

  const handleAccept = async (orderId: string) => {
    try {
      await acceptOrder(orderId);
      await loadData();
    } catch (err) {
      alert('Failed to accept order. It may have been taken.');
    }
  };

  if (loading) return <div className="p-10 text-center">Loading...</div>;

  if (!profile) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-10 text-center space-y-6">
        <Card className="py-12">
          <h2 className="text-2xl font-bold mb-2">Become a Rider</h2>
          <p className="text-gray-500 mb-6">You need to complete your rider application before you can start earning.</p>
          <Link to="/rider/apply"><Button size="lg">Apply Now</Button></Link>
        </Card>
      </div>
    );
  }

  if (profile.approval_status === 'pending') {
    return (
      <div className="max-w-2xl mx-auto px-4 py-10 text-center space-y-6">
        <Card className="py-12">
          <Badge color="amber" className="mb-4">Pending Approval</Badge>
          <h2 className="text-2xl font-bold mb-2">Application Under Review</h2>
          <p className="text-gray-500">We are reviewing your documents. This usually takes 24-48 hours.</p>
        </Card>
      </div>
    );
  }

  if (profile.approval_status === 'rejected') {
    return (
      <div className="max-w-2xl mx-auto px-4 py-10 text-center space-y-6">
        <Card className="py-12">
          <Badge color="red" className="mb-4">Application Rejected</Badge>
          <h2 className="text-2xl font-bold mb-2">Action Required</h2>
          <p className="text-gray-500 mb-6">Reason: {profile.rejection_reason || 'Please contact support.'}</p>
          <Button onClick={() => logout()}>Log Out</Button>
        </Card>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-4 md:px-8 py-10 space-y-8">
      
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          {/* ✅ FIXED: Used user?.full_name here so 'user' is no longer unused */}
          <h1 className="text-2xl md:text-3xl font-bold">
            Welcome{user?.full_name ? `, ${user.full_name}` : ', Rider'}
          </h1>
          <div className="flex items-center gap-2 mt-1">
            <Badge color="green">Approved</Badge>
            <span className="text-sm text-gray-500">★ {profile.rating_avg} ({profile.total_trips} trips)</span>
          </div>
        </div>
        
        <div className="flex items-center gap-4">
          <Button 
            variant={profile.is_online ? "outline" : "primary"} 
            onClick={handleToggleOnline}
            loading={toggleLoading}
            className="gap-2"
          >
            <Power className="w-4 h-4" />
            {profile.is_online ? 'Go Offline' : 'Go Online'}
          </Button>
          
          {/* ✅ FIXED: Added Profile link next to Log out */}
          <div className="flex items-center gap-2">
            <Link to="/profile" className="text-sm text-gray-500 hover:text-primary transition-colors">
              Profile
            </Link>
            <span className="text-gray-300 dark:text-zinc-700">|</span>
            <button onClick={logout} className="text-sm text-gray-500 hover:text-red-500 transition-colors">
              Log out
            </button>
          </div>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <p className="text-sm text-gray-500 mb-1">Available Balance</p>
          <p className="text-3xl font-bold">₦{wallet ? Number(wallet.available_balance).toLocaleString() : '—'}</p>
        </Card>
        <Card>
          <p className="text-sm text-gray-500 mb-1">Pending</p>
          <p className="text-3xl font-bold">₦{wallet ? Number(wallet.pending_balance).toLocaleString() : '—'}</p>
        </Card>
        <Card>
          <p className="text-sm text-gray-500 mb-1">Lifetime Earned</p>
          <p className="text-3xl font-bold">₦{wallet ? Number(wallet.total_earned).toLocaleString() : '—'}</p>
        </Card>
      </div>

      {activeOrders.length > 0 && (
        <div className="space-y-4">
          <h2 className="text-xl font-bold flex items-center gap-2">
            <Navigation className="w-5 h-5 text-primary" /> Active Delivery
          </h2>
          {activeOrders.map(order => (
            <Card key={order.id} className="border-primary shadow-sm bg-primary-light/50 dark:bg-zinc-900">
              <div className="flex justify-between items-start mb-2">
                <p className="font-bold text-lg">{order.order_code}</p>
                <OrderStatusBadge status={order.status} />
              </div>
              <p className="text-sm text-gray-600 dark:text-gray-400 mb-4">
                {order.pickup_address} → {order.dropoff_address}
              </p>
              <Link to={`/rider/orders/${order.id}`}>
                <Button className="w-full">Manage Delivery</Button>
              </Link>
            </Card>
          ))}
        </div>
      )}

      <div className="space-y-4">
        <h2 className="text-xl font-bold flex items-center gap-2">
          <Package className="w-5 h-5 text-gray-400" /> Available Orders
        </h2>
        
        {!profile.is_online ? (
          <Card className="text-center py-10">
            <p className="text-gray-500">You are currently offline. Go online to see delivery requests.</p>
          </Card>
        ) : availableOrders.length === 0 ? (
          <Card className="text-center py-10">
            <p className="text-gray-500">No available orders right now. Checking...</p>
          </Card>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {availableOrders.map(order => (
              <Card key={order.id} className="flex flex-col">
                <div className="flex justify-between items-start mb-2">
                  <p className="font-bold">{order.order_code}</p>
                  <p className="font-bold text-primary">₦{Number(order.proposed_price).toLocaleString()}</p>
                </div>
                <p className="text-sm text-gray-600 mb-1"><strong>From:</strong> {order.pickup_address}</p>
                <p className="text-sm text-gray-600 mb-4"><strong>To:</strong> {order.dropoff_address}</p>
                <Button className="mt-auto w-full" onClick={() => handleAccept(order.id)}>Accept Order</Button>
              </Card>
            ))}
          </div>
        )}
      </div>

      <div className="space-y-4 pt-8 border-t border-gray-200 dark:border-zinc-800">
        <h2 className="text-xl font-bold flex items-center gap-2">
          <History className="w-5 h-5 text-gray-400" /> Delivery History
        </h2>
        
        {completedOrders.length === 0 ? (
          <p className="text-gray-500 text-sm">You haven't completed any deliveries yet.</p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {completedOrders.map(order => (
            <Link to={`/rider/orders/${order.id}`} key={order.id}>
              <Card className="p-4 bg-gray-50 dark:bg-zinc-900/50 hover:shadow-md transition-shadow cursor-pointer">
                <div className="flex justify-between items-start mb-2">
                  <div>
                    <p className="font-bold">{order.order_code}</p>
                    <p className="text-xs text-gray-500">{new Date(order.created_at).toLocaleDateString()}</p>
                  </div>
                  <OrderStatusBadge status={order.status} />
                </div>
                <p className="text-sm font-semibold text-gray-700 dark:text-gray-300">
                  ₦{Number(order.agreed_price || order.proposed_price).toLocaleString()}
                </p>
              </Card>
             </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}