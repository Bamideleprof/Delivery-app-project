import { Routes, Route } from 'react-router-dom';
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

function App() {
  return (
    <Routes>
      {/* Public pages — no shell, full-bleed */}
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route path="/signup" element={<Signup />} />

      {/* Buyer — protected */}
      <Route
        path="/buyer"
        element={
          <ProtectedRoute role="buyer">
            <AppShell>
              <BuyerDashboard />
            </AppShell>
          </ProtectedRoute>
        }
      />

      <Route
        path="/buyer/new-order"
        element={
         <ProtectedRoute role="buyer">
           <AppShell><CreateOrder /></AppShell>
         </ProtectedRoute>
       }
     />

      {/* Rider — protected */}
      <Route
        path="/rider"
        element={
          <ProtectedRoute role="rider">
            <AppShell>
              <RiderDashboard />
            </AppShell>
          </ProtectedRoute>
        }
      />


      {/* Admin — protected */}
      <Route
        path="/admin"
        element={
          <ProtectedRoute role="admin">
            <AppShell>
              <AdminDashboard />
            </AppShell>
          </ProtectedRoute>
        }
      />

      {/* Fallback */}
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}

export default App;