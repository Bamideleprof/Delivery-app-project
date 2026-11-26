// src/App.tsx
import { lazy, Suspense } from 'react';
import { Routes, Route, useLocation } from 'react-router-dom';
import { Toaster } from 'sonner';
import { AppShell } from '@/components/layout/AppShell';
import { ProtectedRoute } from '@/components/auth/ProtectedRoute';
import { useAuth } from '@/hooks/useAuth';

// ─── Lazy-loaded pages ──────────────────────────────────────────────────────
// Named exports → bridged to default exports via `.then(...)`.
const SupportWidget = lazy(() =>
  import('@/components/layout/SupportWidget').then(m => ({ default: m.SupportWidget }))
);

const Landing        = lazy(() => import('@/pages/public/Landing').then(m => ({ default: m.Landing })));
const Login          = lazy(() => import('@/pages/public/Login').then(m => ({ default: m.Login })));
const Signup         = lazy(() => import('@/pages/public/Signup').then(m => ({ default: m.Signup })));
const Terms          = lazy(() => import('@/pages/public/Terms').then(m => ({ default: m.Terms })));
const Privacy        = lazy(() => import('@/pages/public/Privacy').then(m => ({ default: m.Privacy })));

const BuyerDashboard = lazy(() => import('@/pages/buyer/Dashboard').then(m => ({ default: m.BuyerDashboard })));
const CreateOrder    = lazy(() => import('@/pages/buyer/CreateOrder').then(m => ({ default: m.CreateOrder })));
const OrderDetail    = lazy(() => import('@/pages/buyer/OrderDetail').then(m => ({ default: m.OrderDetail })));
// ✅ NEW BUYER PAGES
const BuyerOrders    = lazy(() => import('@/pages/buyer/Orders').then(m => ({ default: m.BuyerOrders })));
const BuyerSearch    = lazy(() => import('@/pages/buyer/Search').then(m => ({ default: m.BuyerSearch })));

const Wallet         = lazy(() => import('@/pages/Wallet').then(m => ({ default: m.Wallet })));
const Profile        = lazy(() => import('@/pages/Profile').then(m => ({ default: m.Profile })));
const Settings       = lazy(() => import('@/pages/Settings').then(m => ({ default: m.Settings })));

const RiderDashboard = lazy(() => import('@/pages/rider/Dashboard').then(m => ({ default: m.RiderDashboard })));
const RiderApply     = lazy(() => import('@/pages/rider/Apply').then(m => ({ default: m.RiderApply })));
const ActiveDelivery = lazy(() => import('@/pages/rider/ActiveDelivery').then(m => ({ default: m.ActiveDelivery })));
// ✅ NEW RIDER PAGES
const RiderEarnings  = lazy(() => import('@/pages/rider/Earnings').then(m => ({ default: m.RiderEarnings })));
const RiderHistory   = lazy(() => import('@/pages/rider/History').then(m => ({ default: m.RiderHistory })));

const AdminDashboard = lazy(() => import('@/pages/admin/Dashboard').then(m => ({ default: m.AdminDashboard })));
const NotFound       = lazy(() => import('@/pages/NotFound').then(m => ({ default: m.NotFound })));
const ForgotPassword = lazy(() => import('@/pages/public/ForgotPassword').then(m => ({ default: m.ForgotPassword })));
const ResetPassword  = lazy(() => import('@/pages/public/ResetPassword').then(m => ({ default: m.ResetPassword })));

// ─── Suspense fallback ──────────────────────────────────────────────────────
function PageSkeleton() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-white dark:bg-zinc-950">
      <div
        className="w-8 h-8 border-2 border-emerald-600 border-t-transparent rounded-full animate-spin"
        aria-label="Loading"
      />
    </div>
  );
}

// ─── App ────────────────────────────────────────────────────────────────────
function App() {
  const { user, loading } = useAuth();
  const location = useLocation();

  const isAdminRoute = location.pathname.startsWith('/admin');
  const isAdminUser = user?.role?.toLowerCase() === 'admin';

  return (
    <>
      <Toaster position="top-center" richColors />

      {!loading && !isAdminRoute && !isAdminUser && (
        <Suspense fallback={null}>
          <SupportWidget />
        </Suspense>
      )}

      <Suspense fallback={<PageSkeleton />}>
        <Routes>
          {/* Public */}
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="/terms" element={<Terms />} />
          <Route path="/privacy" element={<Privacy />} />

          {/* Buyer */}
          <Route path="/buyer" element={<ProtectedRoute><AppShell><BuyerDashboard /></AppShell></ProtectedRoute>} />
          <Route path="/buyer/new-order" element={<ProtectedRoute><AppShell><CreateOrder /></AppShell></ProtectedRoute>} />
          <Route path="/buyer/orders/:id" element={<ProtectedRoute><AppShell><OrderDetail /></AppShell></ProtectedRoute>} />
          {/* ✅ NEW BUYER ROUTES */}
          <Route path="/buyer/orders" element={<ProtectedRoute><AppShell><BuyerOrders /></AppShell></ProtectedRoute>} />
          <Route path="/buyer/search" element={<ProtectedRoute><AppShell><BuyerSearch /></AppShell></ProtectedRoute>} />
          <Route path="/wallet" element={<ProtectedRoute><AppShell><Wallet /></AppShell></ProtectedRoute>} />

          {/* Shared (any logged-in user) */}
          <Route path="/profile" element={<ProtectedRoute><AppShell><Profile /></AppShell></ProtectedRoute>} />
          <Route path="/settings" element={<ProtectedRoute><AppShell><Settings /></AppShell></ProtectedRoute>} />

          {/* Rider */}
          <Route path="/rider" element={<ProtectedRoute role="rider"><AppShell><RiderDashboard /></AppShell></ProtectedRoute>} />
          <Route path="/rider/apply" element={<ProtectedRoute role="rider"><AppShell><RiderApply /></AppShell></ProtectedRoute>} />
          <Route path="/rider/orders/:id" element={<ProtectedRoute role="rider"><AppShell><ActiveDelivery /></AppShell></ProtectedRoute>} />
          {/* ✅ NEW RIDER ROUTES */}
          <Route path="/rider/earnings" element={<ProtectedRoute role="rider"><AppShell><RiderEarnings /></AppShell></ProtectedRoute>} />
          <Route path="/rider/history" element={<ProtectedRoute role="rider"><AppShell><RiderHistory /></AppShell></ProtectedRoute>} />

          {/* Admin */}
          <Route path="/admin" element={<ProtectedRoute role="admin"><AppShell><AdminDashboard /></AppShell></ProtectedRoute>} />

          {/* Forget and reset password  */}
          <Route path="/forgot-password" element={<ForgotPassword />} />
          <Route path="/reset-password" element={<ResetPassword />} />
          
          {/* Catch-all, keep last */}
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Suspense>
    </>
  );
}

export default App;