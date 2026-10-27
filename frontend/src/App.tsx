import { Routes, Route } from 'react-router-dom';
import { Toaster } from 'sonner';
import { AppShell } from '@/components/layout/AppShell';
import { ProtectedRoute } from '@/components/auth/ProtectedRoute';
import { Landing } from '@/pages/public/Landing';
import { Login } from '@/pages/public/Login';
import { Signup } from '@/pages/public/Signup';
import { BuyerDashboard } from '@/pages/buyer/Dashboard';
import { RiderDashboard } from '@/pages/rider/Dashboard';
import { AdminDashboard } from '@/pages/admin/Dashboard';
import { NotFound } from '@/pages/NotFound';
import { CreateOrder } from '@/pages/buyer/CreateOrder';
import { OrderDetail } from '@/pages/buyer/OrderDetail';
import { Wallet } from '@/pages/Wallet';
import { RiderApply } from '@/pages/rider/Apply';
import { ActiveDelivery } from '@/pages/rider/ActiveDelivery';
import { Help } from '@/pages/Help';

function App() {
  return (
    <>
      {/* THE TOASTER MUST BE HERE (Outside of Routes) */}
      <Toaster position="top-center" richColors />
      
      <Routes>
        {/* Public */}
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />
        <Route path="/help" element={<AppShell><Help /></AppShell>} />

        {/* Buyer */}
        <Route path="/buyer" element={<ProtectedRoute role="buyer"><AppShell><BuyerDashboard /></AppShell></ProtectedRoute>} />
        <Route path="/buyer/new-order" element={<ProtectedRoute role="buyer"><AppShell><CreateOrder /></AppShell></ProtectedRoute>} />
        <Route path="/buyer/orders/:id" element={<ProtectedRoute role="buyer"><AppShell><OrderDetail /></AppShell></ProtectedRoute>} />
        <Route path="/wallet" element={<ProtectedRoute role="buyer"><AppShell><Wallet /></AppShell></ProtectedRoute>} />

        {/* Rider */}
        <Route path="/rider" element={<ProtectedRoute role="rider"><AppShell><RiderDashboard /></AppShell></ProtectedRoute>} />
        <Route path="/rider/apply" element={<ProtectedRoute role="rider"><AppShell><RiderApply /></AppShell></ProtectedRoute>} />
        <Route path="/rider/orders/:id" element={<ProtectedRoute role="rider"><AppShell><ActiveDelivery /></AppShell></ProtectedRoute>} />

        {/* Admin */}
        <Route path="/admin" element={<ProtectedRoute role="admin"><AppShell><AdminDashboard /></AppShell></ProtectedRoute>} />

        {/* Fallback */}
        <Route path="*" element={<NotFound />} />
      </Routes>
    </>
  );
}

export default App;