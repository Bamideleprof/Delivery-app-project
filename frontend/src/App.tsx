// import { Routes, Route, useLocation } from 'react-router-dom'; // <-- Added useLocation
// import { Toaster } from 'sonner';
// import { SupportWidget } from '@/components/layout/SupportWidget';
// import { AppShell } from '@/components/layout/AppShell';
// import { ProtectedRoute } from '@/components/auth/ProtectedRoute';
// import { useAuth } from '@/hooks/useAuth'; 
// import { Landing } from '@/pages/public/Landing';
// import { Login } from '@/pages/public/Login';
// import { Signup } from '@/pages/public/Signup';
// import { BuyerDashboard } from '@/pages/buyer/Dashboard';
// import { RiderDashboard } from '@/pages/rider/Dashboard';
// import { AdminDashboard } from '@/pages/admin/Dashboard';
// import { NotFound } from '@/pages/NotFound';
// import { CreateOrder } from '@/pages/buyer/CreateOrder';
// import { OrderDetail } from '@/pages/buyer/OrderDetail';
// import { Wallet } from '@/pages/Wallet';
// import { RiderApply } from '@/pages/rider/Apply';
// import { ActiveDelivery } from '@/pages/rider/ActiveDelivery';

// function App() {
//   const { user, loading } = useAuth();
//   const location = useLocation(); // <-- Get the current URL path

//   // Hide the widget if we are on the admin route OR if the user is an admin
//   const isAdminRoute = location.pathname.startsWith('/admin');
//   const isAdminUser = user?.role?.toLowerCase() === 'admin'; // Force lowercase check

//   return (
//     <>
//       <Toaster position="top-center" richColors />
      
//       {/* 
//         ONLY show the widget if:
//         1. The app has finished loading
//         2. It's NOT the admin route
//         3. The user is NOT an admin
//       */}
//       {!loading && !isAdminRoute && !isAdminUser && <SupportWidget />}
      
//       <Routes>
//         <Route path="/" element={<Landing />} />
//         <Route path="/login" element={<Login />} />
//         <Route path="/signup" element={<Signup />} />

//         <Route path="/buyer" element={<ProtectedRoute role="buyer"><AppShell><BuyerDashboard /></AppShell></ProtectedRoute>} />
//         <Route path="/buyer/new-order" element={<ProtectedRoute role="buyer"><AppShell><CreateOrder /></AppShell></ProtectedRoute>} />
//         <Route path="/buyer/orders/:id" element={<ProtectedRoute role="buyer"><AppShell><OrderDetail /></AppShell></ProtectedRoute>} />
//         <Route path="/wallet" element={<ProtectedRoute role="buyer"><AppShell><Wallet /></AppShell></ProtectedRoute>} />

//         <Route path="/rider" element={<ProtectedRoute role="rider"><AppShell><RiderDashboard /></AppShell></ProtectedRoute>} />
//         <Route path="/rider/apply" element={<ProtectedRoute role="rider"><AppShell><RiderApply /></AppShell></ProtectedRoute>} />
//         <Route path="/rider/orders/:id" element={<ProtectedRoute role="rider"><AppShell><ActiveDelivery /></AppShell></ProtectedRoute>} />

//         <Route path="/admin" element={<ProtectedRoute role="admin"><AppShell><AdminDashboard /></AppShell></ProtectedRoute>} />

//         <Route path="*" element={<NotFound />} />
//       </Routes>
//     </>
//   );
// }

// export default App;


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

const Landing         = lazy(() => import('@/pages/public/Landing').then(m => ({ default: m.Landing })));
const Login           = lazy(() => import('@/pages/public/Login').then(m => ({ default: m.Login })));
const Signup          = lazy(() => import('@/pages/public/Signup').then(m => ({ default: m.Signup })));
const BuyerDashboard  = lazy(() => import('@/pages/buyer/Dashboard').then(m => ({ default: m.BuyerDashboard })));
const CreateOrder     = lazy(() => import('@/pages/buyer/CreateOrder').then(m => ({ default: m.CreateOrder })));
const OrderDetail     = lazy(() => import('@/pages/buyer/OrderDetail').then(m => ({ default: m.OrderDetail })));
const Wallet          = lazy(() => import('@/pages/Wallet').then(m => ({ default: m.Wallet })));
const RiderDashboard  = lazy(() => import('@/pages/rider/Dashboard').then(m => ({ default: m.RiderDashboard })));
const RiderApply      = lazy(() => import('@/pages/rider/Apply').then(m => ({ default: m.RiderApply })));
const ActiveDelivery  = lazy(() => import('@/pages/rider/ActiveDelivery').then(m => ({ default: m.ActiveDelivery })));
const AdminDashboard  = lazy(() => import('@/pages/admin/Dashboard').then(m => ({ default: m.AdminDashboard })));
const NotFound        = lazy(() => import('@/pages/NotFound').then(m => ({ default: m.NotFound })));
const Terms = lazy(() => import('@/pages/public/Terms').then(m => ({ default: m.Terms })));
const Privacy = lazy(() => import('@/pages/public/Privacy').then(m => ({ default: m.Privacy })));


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
          <Route path="/terms" element={<Terms />} />
          <Route path="/privacy" element={<Privacy />} />
        </Routes>
      </Suspense>
    </>
  );
}

export default App;