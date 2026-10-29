import { Routes, Route, useLocation } from 'react-router-dom'; // <-- Added useLocation
import { Toaster } from 'sonner';
import { SupportWidget } from '@/components/layout/SupportWidget';
import { AppShell } from '@/components/layout/AppShell';
import { ProtectedRoute } from '@/components/auth/ProtectedRoute';
import { useAuth } from '@/hooks/useAuth'; 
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

function App() {
  const { user, loading } = useAuth();
  const location = useLocation(); // <-- Get the current URL path

  // Hide the widget if we are on the admin route OR if the user is an admin
  const isAdminRoute = location.pathname.startsWith('/admin');
  const isAdminUser = user?.role?.toLowerCase() === 'admin'; // Force lowercase check

  return (
    <>
      <Toaster position="top-center" richColors />
      
      {/* 
        ONLY show the widget if:
        1. The app has finished loading
        2. It's NOT the admin route
        3. The user is NOT an admin
      */}
      {!loading && !isAdminRoute && !isAdminUser && <SupportWidget />}
      
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />

        <Route path="/buyer" element={<ProtectedRoute role="buyer"><AppShell><BuyerDashboard /></AppShell></ProtectedRoute>} />
        <Route path="/buyer/new-order" element={<ProtectedRoute role="buyer"><AppShell><CreateOrder /></AppShell></ProtectedRoute>} />
        <Route path="/buyer/orders/:id" element={<ProtectedRoute role="buyer"><AppShell><OrderDetail /></AppShell></ProtectedRoute>} />
        <Route path="/wallet" element={<ProtectedRoute role="buyer"><AppShell><Wallet /></AppShell></ProtectedRoute>} />

        <Route path="/rider" element={<ProtectedRoute role="rider"><AppShell><RiderDashboard /></AppShell></ProtectedRoute>} />
        <Route path="/rider/apply" element={<ProtectedRoute role="rider"><AppShell><RiderApply /></AppShell></ProtectedRoute>} />
        <Route path="/rider/orders/:id" element={<ProtectedRoute role="rider"><AppShell><ActiveDelivery /></AppShell></ProtectedRoute>} />

        <Route path="/admin" element={<ProtectedRoute role="admin"><AppShell><AdminDashboard /></AppShell></ProtectedRoute>} />

        <Route path="*" element={<NotFound />} />
      </Routes>
    </>
  );
}

export default App;