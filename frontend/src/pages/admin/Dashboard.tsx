import { useEffect, useState, useRef, type SyntheticEvent } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { toast } from 'sonner';
import L from 'leaflet';
import { MapContainer, TileLayer, Marker, Popup } from 'react-leaflet';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Modal } from '@/components/ui/Modal';
import { Badge } from '@/components/ui/Badge';
import { OrderStatusBadge } from '@/components/order/OrderStatusBadge';
import { SupportChatModal } from '@/components/admin/SupportChatModal';
import { apiClient } from '@/api/client';
import { 
  getPendingRiders, approveRider, rejectRider, getDisputeSummary,
  getAllAdminOrders, getAdminDisputes, resolveDispute, getOrderMessages, getOnlineRiders,
  getAnalytics, getUsers, toggleUserBan, getSupportTickets, resolveSupportTicket,
  type AdminAnalytics, type AdminUser, type SupportTicket, type OrderMessage, type OnlineRider
} from '@/api/admin';
import type { RiderProfile } from '@/types/rider';
import type { Order } from '@/types/order';
import { format } from 'date-fns';
import { Check, X, ShieldAlert, UserCheck, Package, BarChart3, Users, Wallet, Ban, Search, MessageSquare, MapPin, Sparkles, Loader2 } from 'lucide-react';
import { cn } from '@/lib/cn';
import { useSearchParams } from 'react-router-dom';

type Tab = 'analytics' | 'riders' | 'orders' | 'disputes' | 'users' | 'support' | 'map';

export function AdminDashboard() {
  const { user, logout } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const activeTab = (searchParams.get('tab') as Tab) || 'analytics';
  const setActiveTab = (tab: Tab) => setSearchParams({ tab });
  
  const [analytics, setAnalytics] = useState<AdminAnalytics | null>(null);
  const [riders, setRiders] = useState<RiderProfile[]>([]);
  const [approvedRiders, setApprovedRiders] = useState<AdminUser[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [disputes, setDisputes] = useState<Order[]>([]);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  
  const [loading, setLoading] = useState(true);

  // ✅ NEW: Sub-tab state for Riders
  const [riderTab, setRiderTab] = useState<'pending' | 'all'>('pending');

  // AI Summary State
  const [summaries, setSummaries] = useState<Record<string, string>>({});
  const [summarizingId, setSummarizingId] = useState<string | null>(null);

  // Live Map state
  const [onlineRiders, setOnlineRiders] = useState<OnlineRider[]>([]);

  // Notification states
  const [disputeCount, setDisputeCount] = useState(0);
  const prevDisputeCount = useRef(0);
  
  const [newOrderCount, setNewOrderCount] = useState(0);
  const prevOrderCount = useRef(0);
  
  const [tickets, setTickets] = useState<SupportTicket[]>([]);
  const [ticketCount, setTicketCount] = useState(0);
  const prevTicketCount = useRef(0);

  // Modals State
  const [modalType, setModalType] = useState<'reject_rider' | 'resolve_dispute' | 'ban_user' | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [actionType, setActionType] = useState<'refund_buyer' | 'pay_rider' | null>(null);
  const [reasonText, setReasonText] = useState('');
  const [actionLoading, setActionLoading] = useState(false);
  const [banUser, setBanUser] = useState<AdminUser | null>(null);
  
  // Chat States
  const [selectedTicket, setSelectedTicket] = useState<SupportTicket | null>(null);
  const [orderChat, setOrderChat] = useState<{ order: Order, messages: OrderMessage[] } | null>(null);
  const [supportTab, setSupportTab] = useState<'active' | 'history'>('active');
  
  // View Details States
  const [selectedRiderProfile, setSelectedRiderProfile] = useState<RiderProfile | null>(null);
  const [loadingRiderProfile, setLoadingRiderProfile] = useState(false);
  const [selectedCustomer, setSelectedCustomer] = useState<any>(null);
  const [loadingCustomer, setLoadingCustomer] = useState(false);

  const handleViewCustomerDetails = async (userId: string) => {
    try {
      setLoadingCustomer(true);
      const { data } = await apiClient.get(`/admin/users/${userId}`);
      setSelectedCustomer(data);
    } catch (err) {
      toast.error("Failed to load customer details");
    } finally {
      setLoadingCustomer(false);
    }
  };

  const handleViewRiderDetails = async (userId: string) => {
    try {
      setLoadingRiderProfile(true);
      const { data } = await apiClient.get(`/admin/riders/${userId}/profile`);
      setSelectedRiderProfile(data);
    } catch (err) {
      toast.error("Failed to load rider details");
    } finally {
      setLoadingRiderProfile(false);
    }
  };

  const playBeep = () => {
    try {
      const AudioContext = window.AudioContext || (window as any).webkitAudioContext;
      if (!AudioContext) return;
      const ctx = new AudioContext();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.type = 'sine';
      osc.frequency.setValueAtTime(800, ctx.currentTime);
      gain.gain.setValueAtTime(0.1, ctx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.3);
      osc.start();
      osc.stop(ctx.currentTime + 0.3);
    } catch (e) {}
  };
   
  const loadData = async (silent = false) => {
    try {
      if (!silent) setLoading(true);
      
      const disputeRes = await getAdminDisputes();
      const openDisputes = disputeRes.items.filter(d => !d.dispute_resolved_at);
      const currentDisputeCount = openDisputes.length;
      
      if (currentDisputeCount > prevDisputeCount.current && prevDisputeCount.current !== 0) {
        playBeep();
        toast.info('🚨 New Dispute Reported!', { duration: 5000 });
      }
      prevDisputeCount.current = currentDisputeCount;
      setDisputeCount(currentDisputeCount);

      const pendingTickets = await getSupportTickets();
      if (pendingTickets.length > prevTicketCount.current && prevTicketCount.current !== 0) {
        playBeep();
        toast.info('🚨 New Support Ticket!', { duration: 5000 });
      }
      prevTicketCount.current = pendingTickets.length;
      setTicketCount(pendingTickets.length);

      const ordersRes = await getAllAdminOrders();
      if (ordersRes.total > prevOrderCount.current && prevOrderCount.current !== 0) {
        const diff = ordersRes.total - prevOrderCount.current;
        setNewOrderCount(prev => prev + diff);
        playBeep();
        toast.info(`🚨 ${diff} New Delivery Order(s) Received!`, { duration: 5000 });
      }
      prevOrderCount.current = ordersRes.total;

      if (activeTab === 'analytics') {
        setAnalytics(await getAnalytics());
      }
      else if (activeTab === 'riders') {
        // ✅ Updated: Fetch based on sub-tab
        if (riderTab === 'pending') {
          setRiders(await getPendingRiders());
        } else {
          const allUsers = await getUsers();
          setRiders(allUsers.filter(u => u.role === 'rider') as any);
        }
      }
      else if (activeTab === 'orders') {
        setOrders(ordersRes.items);
        const allUsers = await getUsers();
        setApprovedRiders(allUsers.filter(u => u.role === 'rider' && u.is_active));
      }
      else if (activeTab === 'disputes') {
        setDisputes(disputeRes.items);
      }
      else if (activeTab === 'users') {
        setUsers(await getUsers(searchQuery));
      }
      else if (activeTab === 'support') {
        if (supportTab === 'active') {
          setTickets(pendingTickets);
        } else {
          const historyRes = await apiClient.get('/support/tickets/history');
          setTickets(historyRes.data);
        }
      }
      else if (activeTab === 'map') {
        setOnlineRiders(await getOnlineRiders());
      }
    } catch (err) { 
      toast.error('Failed to load data'); 
    } finally { 
      if (!silent) setLoading(false); 
    }
  };

  useEffect(() => {
    loadData();
    const interval = setInterval(() => loadData(true), 30000);
    return () => clearInterval(interval);
  }, [activeTab, supportTab, riderTab]); // ✅ Added riderTab

  const handleSearchUsers = (e: SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    loadData();
  };

  const handleApprove = async (id: string) => {
    await approveRider(id);
    toast.success('Rider approved!');
    loadData();
  };

  const handleToggleBanClick = (u: AdminUser) => {
    setBanUser(u);
    setModalType('ban_user');
  };

  const handleConfirmBan = async () => {
    if (!banUser) return;
    try {
      setActionLoading(true);
      await toggleUserBan(banUser.id);
      toast.success(`User ${banUser.is_active ? 'banned' : 'unbanned'} successfully`);
      setModalType(null);
      setBanUser(null);
      loadData();
    } catch (err) { toast.error('Action failed'); } 
    finally { setActionLoading(false); }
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
      toast.success(`Dispute resolved`);
      setModalType(null);
      setReasonText('');
      loadData();
    } catch (err) { toast.error('Failed to resolve dispute'); } 
    finally { setActionLoading(false); }
  };
  
  const handleSummarize = async (orderId: string) => {
    try {
      setSummarizingId(orderId);
      const res = await getDisputeSummary(orderId);
      setSummaries(prev => ({ ...prev, [orderId]: res.summary }));
    } catch (err) {
      toast.error("Failed to generate AI summary.");
    } finally {
      setSummarizingId(null);
    }
  };

  const riderIcon = L.divIcon({
    className: 'bg-transparent',
    html: `<div class="w-6 h-6 bg-primary rounded-full border-4 border-white shadow-lg animate-pulse"></div>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold">Admin Control Panel</h1>
          <p className="text-sm text-gray-500 mt-1">{user?.full_name}</p>
        </div>
        <Button variant="outline" size="sm" onClick={logout}>Log out</Button>
      </div>

      {/* ✅ MODERNIZED: Swipeable Pill Tabs */}
      <div className="flex gap-2 overflow-x-auto pb-2 scrollbar-hide snap-x">
        <TabButton active={activeTab === 'analytics'} onClick={() => setActiveTab('analytics')} icon={<BarChart3 className="w-4 h-4" />} label="Analytics" />
        <TabButton active={activeTab === 'riders'} onClick={() => setActiveTab('riders')} icon={<UserCheck className="w-4 h-4" />} label="Riders" />
        <TabButton active={activeTab === 'orders'} onClick={() => { setActiveTab('orders'); setNewOrderCount(0); }} icon={<Package className="w-4 h-4" />} label="Orders" badge={newOrderCount > 0 ? newOrderCount : undefined} />
        <TabButton active={activeTab === 'disputes'} onClick={() => setActiveTab('disputes')} icon={<ShieldAlert className="w-4 h-4" />} label="Disputes" badge={disputeCount > 0 ? disputeCount : undefined} />
        <TabButton active={activeTab === 'support'} onClick={() => setActiveTab('support')} icon={<MessageSquare className="w-4 h-4" />} label="Support" badge={ticketCount > 0 ? ticketCount : undefined} />
        <TabButton active={activeTab === 'users'} onClick={() => setActiveTab('users')} icon={<Users className="w-4 h-4" />} label="Users" />
        <TabButton active={activeTab === 'map'} onClick={() => setActiveTab('map')} icon={<MapPin className="w-4 h-4" />} label="Live Map" />
      </div>

      {loading ? (
        <div className="text-center py-10 text-gray-500">Loading...</div>
      ) : (
        <>
          {/* ANALYTICS TAB */}
          {activeTab === 'analytics' && analytics && (
             <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
              <Card className="bg-primary text-white border-0">
                <div className="flex items-center gap-3 mb-2 opacity-80">
                  <Wallet className="w-5 h-5" />
                  <p className="font-medium">Total Revenue</p>
                </div>
                <p className="text-4xl font-bold">₦{analytics.total_revenue.toLocaleString()}</p>
              </Card>
              <Card>
                <div className="flex items-center gap-3 mb-2 text-gray-500">
                  <Package className="w-5 h-5" />
                  <p className="font-medium">Trips Today</p>
                </div>
                <p className="text-4xl font-bold">{analytics.trips_today}</p>
              </Card>
              <Card>
                <div className="flex items-center gap-3 mb-2 text-gray-500">
                  <Users className="w-5 h-5" />
                  <p className="font-medium">Total Users</p>
                </div>
                <p className="text-4xl font-bold">{analytics.total_users}</p>
              </Card>
              <Card>
                <div className="flex items-center gap-3 mb-2 text-gray-500">
                  <UserCheck className="w-5 h-5 text-green-500" />
                  <p className="font-medium">Online Riders</p>
                </div>
                <p className="text-4xl font-bold">{analytics.online_riders}</p>
              </Card>
            </div>
          )}

          {/* ✅ UPDATED: RIDERS TAB WITH SUB-TABS */}
          {activeTab === 'riders' && (
             <div className="space-y-4">
              {/* Sub-tabs for Pending vs All Riders */}
              <div className="flex gap-4 border-b border-gray-200 dark:border-zinc-800 pb-2">
                <button
                  onClick={() => setRiderTab('pending')}
                  className={`font-semibold pb-2 ${riderTab === 'pending' ? 'text-primary border-b-2 border-primary' : 'text-gray-500'}`}
                >
                  Pending Applications
                </button>
                <button
                  onClick={() => setRiderTab('all')}
                  className={`font-semibold pb-2 ${riderTab === 'all' ? 'text-primary border-b-2 border-primary' : 'text-gray-500'}`}
                >
                  All Riders
                </button>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                {riders.length === 0 ? (
                  <p className="text-gray-500">No riders found.</p>
                ) : (
                  riders.map((r: any) => (
                    <Card key={r.id} className="space-y-4">
                      <div className="flex justify-between items-start">
                        <div>
                          <h3 className="font-bold">{r.bike_plate_number || 'Bike N/A'}</h3>
                          <p className="text-sm text-gray-700 dark:text-gray-300 mt-1">
                            <span className="font-semibold capitalize">{r.id_type?.replace('_', ' ') || 'ID'}:</span> {r.id_number || 'N/A'}
                          </p>
                          <p className="text-sm text-gray-700 dark:text-gray-300">
                            <span className="font-semibold">Phone:</span> {r.user_phone || r.phone || 'N/A'}
                          </p>
                        </div>
                        <Badge color={r.approval_status === 'approved' || r.is_active ? 'green' : 'amber'}>
                          {r.approval_status || (r.is_active ? 'Active' : 'Pending')}
                        </Badge>
                      </div>
                      
                      {riderTab === 'pending' && (
                        <div className="flex gap-2 pt-2 border-t dark:border-zinc-800">
                          <Button variant="success" size="sm" className="flex-1" onClick={() => handleApprove(r.id)}> 
                            <Check className="w-4 h-4 mr-1.5" /> Approve
                          </Button>
                          <Button variant="danger" size="sm" className="flex-1" onClick={() => { setSelectedId(r.id); setModalType('reject_rider'); }}> 
                            <X className="w-4 h-4 mr-1.5" /> Reject
                          </Button>
                        </div>
                      )}
                    </Card>
                  ))
                )}
              </div>
            </div>
          )}

          {/* ORDERS TAB */}
          {activeTab === 'orders' && (
             <div className="space-y-3">
              {orders.map(o => {
                // Check if order is older than 2 hours AND still in transit
                const hoursOld = (new Date().getTime() - new Date(o.created_at).getTime()) / 36e5;
                const isBreached = hoursOld > 2 && o.status === 'in_transit';

                return (
                  <Card key={o.id} className={cn("flex flex-col md:flex-row md:items-center justify-between p-4 gap-4", isBreached ? "border-red-500 border-2 shadow-red-100" : "")}>
                    <div>
                      <p className="font-bold flex items-center gap-2">
                        {o.order_code}
                        {isBreached && (
                          <span className="bg-red-100 text-red-700 text-xs px-2 py-0.5 rounded-full animate-pulse">
                            SLA Breached!
                          </span>
                        )}
                      </p>
                      <p className="text-xs text-gray-500">{format(new Date(o.created_at), 'MMM d, h:mm a')}</p>
                    </div>
                    
                    <div className="flex flex-col md:flex-row md:items-center gap-4 text-right">
                      <div>
                        <OrderStatusBadge status={o.status} />
                        <p className="font-semibold mt-1">₦{Number(o.proposed_price).toLocaleString()}</p>
                      </div>

                      {/* Assign Rider Dropdown */}
                      <div className="flex items-center gap-2">
                        {!o.rider_id && ['requested', 'negotiating', 'agreed'].includes(o.status) && (
                          <select 
                            className="text-xs border rounded p-2 dark:bg-zinc-800 dark:border-zinc-700 outline-none focus:border-primary cursor-pointer"
                            onChange={async (e) => {
                              if (!e.target.value) return;
                              try {
                                await apiClient.post(`/admin/orders/${o.id}/assign/${e.target.value}`);
                                toast.success('Rider assigned successfully!');
                                loadData(); 
                              } catch (err) {
                                toast.error('Failed to assign rider');
                              }
                            }}
                          >
                            <option value="">Assign Rider...</option>
                            {approvedRiders.map(r => (
                              <option key={r.id} value={r.id}>{r.full_name}</option>
                            ))}
                          </select>
                        )}
                      </div>

                      <Button 
                        variant="outline" 
                        size="sm" 
                        onClick={async (e) => {
                          e.preventDefault();
                          try {
                            const msgs = await getOrderMessages(o.id);
                            setOrderChat({ order: o, messages: msgs });
                          } catch (err: any) {
                            console.error("Failed to load order chat:", err);
                            toast.error("Could not load chat. The order may have no messages.");
                            setOrderChat({ order: o, messages: [] });
                          }
                        }}
                      >
                        <MessageSquare className="w-4 h-4 mr-1" /> View Chat
                      </Button>
                    </div>
                  </Card>
                );
              })}
            </div>
          )}

          {/* DISPUTES TAB */}
          {activeTab === 'disputes' && (
             <div className="space-y-4">
              {disputes.length === 0 ? <p className="text-gray-500">No dispute records found.</p> : disputes.map(o => {
                const isResolved = o.dispute_resolved_at !== null;
                return (
                  <Card key={o.id} className={isResolved ? "border-gray-200 dark:border-zinc-800 opacity-75" : "border-red-200 dark:border-red-900 space-y-3"}>
                    <div className="flex justify-between items-start">
                      <div>
                        <p className={`font-bold ${isResolved ? 'text-gray-500' : 'text-red-600'}`}>
                          {o.order_code}
                        </p>
                        <p className="text-sm text-gray-500">{format(new Date(o.created_at), 'MMM d, yyyy • h:mm a')}</p>
                      </div>
                      <Badge color={isResolved ? "green" : "red"}>
                        {isResolved ? 'Resolved' : 'Under Review'}
                      </Badge>
                    </div>
                    
                    <div className={`p-3 rounded-lg text-sm ${isResolved ? 'bg-gray-50 dark:bg-zinc-900' : 'bg-red-50 dark:bg-red-950/30'}`}>
                      <p className="font-semibold text-gray-700 dark:text-gray-300 mb-1">Reason Reported:</p>
                      <p className={isResolved ? 'text-gray-600' : 'text-red-700 dark:text-red-400'}>
                        {o.dispute_reason || 'No reason provided'}
                      </p>
                    </div>

                    {!isResolved && (
                      <div className="mt-2">
                        {!summaries[o.id] ? (
                          <Button 
                            variant="outline" 
                            size="sm" 
                            onClick={() => handleSummarize(o.id)}
                            disabled={summarizingId === o.id}
                            className="w-full text-purple-600 border-purple-200 hover:bg-purple-50"
                          >
                            {summarizingId === o.id ? (
                              <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> Analyzing Chat...</>
                            ) : (
                              <><Sparkles className="w-4 h-4 mr-2" /> Summarize Dispute with AI</>
                            )}
                          </Button>
                        ) : (
                          <div className="bg-purple-50 dark:bg-purple-950/20 p-3 rounded-lg text-sm border border-purple-100 dark:border-purple-900/30">
                            <p className="font-semibold text-purple-800 dark:text-purple-300 mb-1 flex items-center gap-1">
                              <Sparkles className="w-3 h-3" /> AI Summary
                            </p>
                            <div className="text-purple-700 dark:text-purple-400 whitespace-pre-wrap">
                              {summaries[o.id]}
                            </div>
                          </div>
                        )}
                      </div>
                    )}

                    {isResolved ? (
                      <div className="bg-green-50 dark:bg-green-950/20 p-3 rounded-lg text-sm border border-green-100 dark:border-green-900/30">
                        <p className="font-semibold text-green-800 dark:text-green-300 mb-1">Admin Resolution:</p>
                        <p className="text-green-700 dark:text-green-400">{o.dispute_resolution_notes}</p>
                        <p className="text-xs text-green-600 mt-2">Resolved on {format(new Date(o.dispute_resolved_at!), 'MMM d, h:mm a')}</p>
                      </div>
                    ) : (
                      <div className="flex gap-2 mt-3 pt-3 border-t border-red-200 dark:border-red-900/50">
                        <Button variant="outline" size="sm" className="flex-1 text-red-600 border-red-200 hover:bg-red-50" onClick={() => { setSelectedId(o.id); setActionType('refund_buyer'); setModalType('resolve_dispute'); }}>Refund Buyer</Button>
                        <Button variant="outline" size="sm" className="flex-1 text-green-600 border-green-200 hover:bg-green-50" onClick={() => { setSelectedId(o.id); setActionType('pay_rider'); setModalType('resolve_dispute'); }}>Pay Rider</Button>
                      </div>
                    )}
                  </Card>
                );
              })}
            </div>
          )}

          {/* SUPPORT TAB */}
          {activeTab === 'support' && (
            <div className="space-y-4">
              <div className="flex gap-4 border-b border-gray-200 dark:border-zinc-800 pb-2">
                <button
                  onClick={() => setSupportTab('active')}
                  className={`font-semibold pb-2 ${
                    supportTab === 'active' 
                      ? 'text-primary border-b-2 border-primary' 
                      : 'text-gray-500 hover:text-gray-700'
                  }`}
                >
                  Active Tickets
                </button>
                <button
                  onClick={() => setSupportTab('history')}
                  className={`font-semibold pb-2 ${
                    supportTab === 'history' 
                      ? 'text-primary border-b-2 border-primary' 
                      : 'text-gray-500 hover:text-gray-700'
                  }`}
                >
                  Resolved History
                </button>
              </div>

              {tickets.length === 0 ? (
                <p className="text-gray-500 py-4">
                  {supportTab === 'active' ? 'No pending support tickets.' : 'No resolved tickets found.'}
                </p>
              ) : (
                tickets.map(t => (
                  <Card key={t.id} className="border-blue-200 dark:border-blue-900 space-y-3">
                    <div className="flex justify-between items-start">
                      <div>
                        <p className="font-bold text-blue-600">
                          {supportTab === 'active' ? 'AI Escalation' : 'Resolved Ticket'}
                        </p>
                        <p className="text-sm text-gray-500">{format(new Date(t.created_at), 'MMM d, yyyy • h:mm a')}</p>
                      </div>
                      <div className="flex gap-2">
                        <Badge color={t.role === 'rider' ? 'green' : 'blue'}>
                          {t.role.toUpperCase()}
                        </Badge>
                        <Badge color={supportTab === 'active' ? "blue" : "green"}>
                          {supportTab === 'active' ? 'Pending' : 'Resolved'}
                        </Badge>
                      </div>
                    </div>
                        
                    <div className="bg-blue-50 dark:bg-blue-950/30 p-3 rounded-lg text-sm">
                      <p className="font-semibold text-blue-800 dark:text-blue-300 mb-1">User Question:</p>
                      <p className="text-blue-700 dark:text-blue-400">{t.question}</p>
                    </div>
                        
                    <div className="flex gap-2 mt-3 pt-3 border-t border-blue-200 dark:border-blue-900/50">
                      <Button variant="primary" size="sm" className="flex-1" onClick={() => setSelectedTicket(t)}>
                        {supportTab === 'active' ? 'Open Live Chat' : 'View Log'}
                      </Button>
                      
                      {supportTab === 'active' && (
                        <Button variant="outline" size="sm" className="flex-1 text-green-600 border-green-200 hover:bg-green-50" onClick={async () => {
                          await resolveSupportTicket(t.id);
                          loadData();
                        }}>
                          Mark as Resolved
                        </Button>
                      )}
                    </div>
                  </Card>
                ))
              )}
            </div>
          )}

          {/* USERS TAB */}
          {activeTab === 'users' && (
            <div className="space-y-4">
              <form onSubmit={handleSearchUsers} className="flex gap-2 max-w-md">
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input 
                    type="text" 
                    placeholder="Search by name or phone..." 
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="w-full pl-9 pr-4 py-2 text-sm rounded-btn border border-gray-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 outline-none focus:border-primary"
                  />
                </div>
                <Button type="submit">Search</Button>
              </form>

              <div className="space-y-3">
                {users.map(u => (
                  <Card key={u.id} className="flex items-center justify-between p-4">
                    <div>
                      <p className="font-bold">{u.full_name}</p>
                      <p className="text-sm text-gray-500">{u.phone} • <span className="capitalize">{u.role}</span></p>
                    </div>
                    <div className="flex items-center gap-3">
                      <Badge color={u.is_active ? "green" : "red"}>
                        {u.is_active ? 'Active' : 'Banned'}
                      </Badge>

                      {u.role === 'buyer' && (
                        <Button 
                          variant="outline" 
                          size="sm" 
                          onClick={() => handleViewCustomerDetails(u.id)}
                        >
                          View Details
                        </Button>
                      )}

                      {u.role === 'rider' && (
                        <Button 
                          variant="outline" 
                          size="sm" 
                          onClick={() => handleViewRiderDetails(u.id)}
                        >
                          View Details
                        </Button>
                      )}

                      {u.role !== 'admin' && (
                        <Button 
                          variant={u.is_active ? "danger" : "outline"} 
                          size="sm"
                          onClick={() => handleToggleBanClick(u)}
                        >
                          <Ban className="w-4 h-4 mr-1" />
                          {u.is_active ? 'Ban' : 'Unban'}
                        </Button>
                      )}
                    </div>
                  </Card>
                ))}
              </div>
            </div>
          )}

          {/* LIVE MAP TAB */}
          {activeTab === 'map' && (
            <div className="space-y-4">
              <div className="flex justify-between items-center">
                <h2 className="text-lg font-bold">Online Riders ({onlineRiders.length})</h2>
                <Button size="sm" onClick={() => loadData()} variant="outline">Refresh Map</Button>
              </div>
              
              <div className="h-150 w-full rounded-card overflow-hidden border border-gray-200 dark:border-zinc-800 shadow-sm relative z-0">
                <MapContainer 
                  center={onlineRiders.length > 0 ? [onlineRiders[0].lat, onlineRiders[0].lng] : [9.0820, 8.6753]} 
                  zoom={onlineRiders.length > 0 ? 12 : 6} 
                  style={{ height: '100%', width: '100%' }}
                >
                  <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
                  {onlineRiders.map(rider => (
                    <Marker key={rider.id} position={[rider.lat, rider.lng]} icon={riderIcon}>
                      <Popup>
                        <RiderMapPopup rider={rider} />
                      </Popup>
                    </Marker>
                  ))}
                </MapContainer>
              </div>
            </div>
          )}
        </>
      )}

      {/* MODALS */}
      <Modal isOpen={modalType === 'reject_rider'} onClose={() => setModalType(null)} title="Reject Rider">
        <textarea value={reasonText} onChange={(e) => setReasonText(e.target.value)} className="w-full px-3.5 py-2.5 rounded-btn border border-gray-300 dark:border-zinc-700 min-h-20 resize-none mb-4" placeholder="Reason for rejection..." />
        <div className="flex gap-3">
          <Button variant="outline" className="flex-1" onClick={() => setModalType(null)}>Cancel</Button>
          <Button variant="danger" className="flex-1" onClick={handleRejectSubmit} loading={actionLoading} disabled={reasonText.length < 3}>Reject</Button>
        </div>
      </Modal>

      <Modal isOpen={modalType === 'resolve_dispute'} onClose={() => setModalType(null)} title={`Resolve: ${actionType === 'refund_buyer' ? 'Refund Buyer' : 'Pay Rider'}`}>
        <textarea value={reasonText} onChange={(e) => setReasonText(e.target.value)} className="w-full px-3.5 py-2.5 rounded-btn border border-gray-300 dark:border-zinc-700 min-h-20 resize-none mb-4" placeholder="Resolution notes..." />
        <div className="flex gap-3">
          <Button variant="outline" className="flex-1" onClick={() => setModalType(null)}>Cancel</Button>
          <Button variant="primary" className="flex-1" onClick={handleResolveSubmit} loading={actionLoading} disabled={reasonText.length < 3}>Submit</Button>
        </div>
      </Modal>

      <Modal isOpen={modalType === 'ban_user'} onClose={() => setModalType(null)} title={banUser?.is_active ? "Ban User" : "Unban User"}>
        <p className="text-gray-500 mb-6">Are you sure you want to {banUser?.is_active ? 'ban' : 'unban'} <strong>{banUser?.full_name}</strong>?</p>
        <div className="flex gap-3">
          <Button variant="outline" className="flex-1" onClick={() => setModalType(null)}>Cancel</Button>
          <Button variant={banUser?.is_active ? "danger" : "primary"} className="flex-1" onClick={handleConfirmBan} loading={actionLoading}>Yes, {banUser?.is_active ? 'Ban' : 'Unban'}</Button>
        </div>
      </Modal>

      {/* ADMIN ORDER CHAT MONITOR */}
      <Modal isOpen={!!orderChat} onClose={() => setOrderChat(null)} title="Order Chat History">
        <div className="h-64 overflow-y-auto bg-gray-50 dark:bg-zinc-900 rounded-lg p-3 space-y-3 mb-4">
          {orderChat?.messages.length === 0 ? (
            <p className="text-center text-gray-400 text-sm mt-10">No messages in this order.</p>
          ) : (
            orderChat?.messages.map((m) => {
              const isSystem = m.message_type === 'system';
              const isCustomer = m.sender_id === orderChat.order.buyer_id;
              const isRider = m.sender_id === orderChat.order.rider_id;
              
              if (isSystem) {
                return (
                  <div key={m.id} className="flex justify-center">
                    <span className="text-xs text-gray-500 bg-gray-200 dark:bg-zinc-800 px-3 py-1 rounded-full">
                      {m.content}
                    </span>
                  </div>
                );
              }

              if (m.message_type === 'image') {
                return (
                  <div key={m.id} className="flex flex-col mr-auto items-start max-w-[85%]">
                    <span className="text-[10px] font-semibold mb-1 text-gray-500">
                      {isCustomer ? 'Customer' : isRider ? 'Rider' : 'User'} • {format(new Date(m.created_at), 'h:mm a')}
                    </span>
                    <a href={m.attachment_url || ''} target="_blank" rel="noreferrer">
                      <img 
                        src={m.attachment_url || ''} 
                        alt="Delivery proof" 
                        className="rounded-xl max-w-50 h-auto shadow-sm border border-gray-200 hover:opacity-90 cursor-pointer" 
                      />
                    </a>
                  </div>
                );
              }

              return (
                <div key={m.id} className={cn("flex flex-col max-w-[85%]", isCustomer ? "mr-auto items-start" : "ml-auto items-end")}>
                  <span className="text-[10px] font-semibold mb-1 text-gray-500">
                    {isCustomer ? 'Customer' : isRider ? 'Rider' : 'User'} • {format(new Date(m.created_at), 'h:mm a')}
                  </span>
                  <div className={cn("px-3 py-2 rounded-xl text-sm shadow-sm", isCustomer ? "bg-white dark:bg-zinc-800 text-gray-900 dark:text-gray-100 rounded-tl-sm" : "bg-primary text-white rounded-tr-sm")}>
                    {m.content}
                  </div>
                </div>
              );
            })
          )}
        </div>
        <Button className="w-full" onClick={() => setOrderChat(null)}>Close</Button>
      </Modal>

      {/* ✅ NEW: Rider Details Modal */}
      <Modal 
        isOpen={!!selectedRiderProfile || loadingRiderProfile} 
        onClose={() => setSelectedRiderProfile(null)} 
        title="Rider Registration Details"
       >
        {loadingRiderProfile ? (
          <p className="text-center py-4 text-gray-500">Loading details...</p>
        ) : selectedRiderProfile ? (
          <div className="space-y-4">
            <div className="bg-gray-50 dark:bg-zinc-900 p-4 rounded-lg space-y-2">
              <p className="text-sm"><strong className="text-gray-600 dark:text-gray-400">Bike Plate:</strong> {selectedRiderProfile.bike_plate_number}</p>
              <p className="text-sm capitalize"><strong className="text-gray-600 dark:text-gray-400">ID Type:</strong> {selectedRiderProfile.id_type.replace('_', ' ')}</p>
              <p className="text-sm"><strong className="text-gray-600 dark:text-gray-400">ID Number:</strong> {selectedRiderProfile.id_number}</p>
              <p className="text-sm"><strong className="text-gray-600 dark:text-gray-400">Phone:</strong> {selectedRiderProfile.user_phone || 'Not provided'}</p>
              <p className="text-sm"><strong className="text-gray-600 dark:text-gray-400">Status:</strong> <span className="capitalize">{selectedRiderProfile.approval_status}</span></p>
              <p className="text-sm"><strong className="text-gray-600 dark:text-gray-400">Rating:</strong> ★ {selectedRiderProfile.rating_avg} ({selectedRiderProfile.total_trips} trips)</p>
            </div>
            
            <div className="flex gap-4">
              <div className="flex-1">
                <p className="text-xs text-gray-500 mb-1">ID Photo</p>
                <img src={selectedRiderProfile.id_photo_url} alt="ID" className="w-full h-32 object-cover rounded-lg border" />
              </div>
              <div className="flex-1">
                <p className="text-xs text-gray-500 mb-1">Bike Photo</p>
                <img src={selectedRiderProfile.bike_photo_url} alt="Bike" className="w-full h-32 object-cover rounded-lg border" />
              </div>
            </div>

            <Button className="w-full mt-4" onClick={() => setSelectedRiderProfile(null)}>
              Close
            </Button>
          </div>
        ) : null}
      </Modal>

            {/* ✅ NEW: Customer Details Modal */}
      <Modal 
        isOpen={!!selectedCustomer || loadingCustomer} 
        onClose={() => setSelectedCustomer(null)} 
        title="Customer Details"
      >
        {loadingCustomer ? (
          <p className="text-center py-4 text-gray-500">Loading details...</p>
        ) : selectedCustomer ? (
          <div className="space-y-4">
            <div className="bg-gray-50 dark:bg-zinc-900 p-4 rounded-lg space-y-3 text-sm">
              <div className="flex justify-between border-b border-gray-200 dark:border-zinc-800 pb-2">
                <span className="text-gray-500">Full Name</span>
                <span className="font-semibold">{selectedCustomer.full_name}</span>
              </div>
              <div className="flex justify-between border-b border-gray-200 dark:border-zinc-800 pb-2">
                <span className="text-gray-500">Email</span>
                <span className="font-semibold">{selectedCustomer.email || 'N/A'}</span>
              </div>
              <div className="flex justify-between border-b border-gray-200 dark:border-zinc-800 pb-2">
                <span className="text-gray-500">Phone</span>
                <span className="font-semibold">{selectedCustomer.phone || 'N/A'}</span>
              </div>
              
              {/* KYC Details */}
              <div className="flex justify-between border-b border-gray-200 dark:border-zinc-800 pb-2">
                <span className="text-gray-500">BVN</span>
                <span className="font-semibold">{selectedCustomer.bvn || 'Not provided'}</span>
              </div>
              <div className="flex justify-between border-b border-gray-200 dark:border-zinc-800 pb-2">
                <span className="text-gray-500">NIN</span>
                <span className="font-semibold">{selectedCustomer.nin || 'Not provided'}</span>
              </div>

              {/* Bank Details */}
              <div className="flex justify-between border-b border-gray-200 dark:border-zinc-800 pb-2">
                <span className="text-gray-500">Bank Name</span>
                <span className="font-semibold">{selectedCustomer.bank_name || 'Not provided'}</span>
              </div>
              <div className="flex justify-between border-b border-gray-200 dark:border-zinc-800 pb-2">
                <span className="text-gray-500">Account Number</span>
                <span className="font-semibold">{selectedCustomer.account_number || 'Not provided'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Account Name</span>
                <span className="font-semibold">{selectedCustomer.account_name || 'Not provided'}</span>
              </div>
            </div>

            <Button className="w-full mt-2" onClick={() => setSelectedCustomer(null)}>
              Close
            </Button>
          </div>
        ) : null}
      </Modal>

      {/* SUPPORT CHAT MODAL */}
      <SupportChatModal 
        ticket={selectedTicket} 
        onClose={() => setSelectedTicket(null)} 
        isReadOnly={supportTab === 'history'} 
             />
           </div>
         );
       }

// ✅ MODERNIZED TabButton
function TabButton({ active, onClick, icon, label, badge }: { active: boolean, onClick: () => void, icon: React.ReactNode, label: string, badge?: number }) {
  return (
    <button 
      onClick={onClick} 
      className={cn(
        "flex items-center gap-2 px-4 py-2 text-sm font-medium rounded-full transition-all whitespace-nowrap snap-start",
        active 
          ? "bg-primary text-white shadow-md shadow-primary/20" 
          : "bg-white dark:bg-zinc-900 border border-gray-200 dark:border-zinc-800 text-gray-600 dark:text-gray-400 hover:bg-gray-50 dark:hover:bg-zinc-800"
      )}
    >
      {icon} {label}
      {badge !== undefined && (
        <span className={cn(
          "flex items-center justify-center text-[10px] font-bold h-5 w-5 rounded-full ml-1",
          active ? "bg-white text-primary" : "bg-red-500 text-white"
        )}>
          {badge}
        </span>
      )}
    </button>
  );
}

function RiderMapPopup({ rider }: { rider: OnlineRider }) {
  const [address, setAddress] = useState<string>('Loading address...');

  useEffect(() => {
    fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${rider.lat}&lon=${rider.lng}`)
      .then(res => res.json())
      .then(data => {
        if (data && data.display_name) {
          const shortAddress = data.display_name.split(',').slice(0, 3).join(',');
          setAddress(shortAddress);
        } else {
          setAddress('Address not found');
        }
      })
      .catch(() => setAddress('Could not load address'));
  }, [rider.lat, rider.lng]);

  return (
    <div className="text-center min-w-50">
      <p className="font-bold text-gray-900">{rider.name}</p>
      <p className="text-xs text-gray-500 mb-1">Bike: {rider.bike}</p>
      <div className="bg-gray-50 p-2 rounded text-xs text-primary font-medium mt-1">
        📍 {address}
      </div>
    </div>
  );
}