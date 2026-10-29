import { useState, type SyntheticEvent } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Card } from '@/components/ui/Card';
import { useAuth } from '@/hooks/useAuth';
import { extractErrorMessage } from '@/api/client';
import { dashboardForRole } from '@/components/auth/ProtectedRoute';
import { getRoleLabel } from '@/lib/constants';
import type { UserRole } from '@/types/user';
import { Lock } from 'lucide-react';

type LoginRole = 'buyer' | 'rider' | 'admin';

export function Login() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { login, logout } = useAuth();

  const urlRole = searchParams.get('role') as LoginRole | null;
  const currentRole = urlRole || 'buyer';

  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: SyntheticEvent<HTMLFormElement>): Promise<void> {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const user = await login({ phone, password });
      
      if (user.role !== currentRole) {
        logout();
        setError(`This is a ${getRoleLabel(currentRole)} login portal. Your account is registered as a ${getRoleLabel(user.role)}.`);
        return;
      }

      navigate(dashboardForRole(user.role as UserRole), { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-10 bg-gray-50 dark:bg-zinc-950">
      <Card className="w-full max-w-md">
        
        <h1 className="text-2xl font-bold mb-1 flex items-center gap-2">
          {currentRole === 'admin' && <Lock className="w-5 h-5 text-primary" />}
          {getRoleLabel(currentRole)} Login
        </h1>
        
        <p className="text-sm text-gray-500 dark:text-gray-400 mb-6">
          {currentRole === 'buyer' 
            ? 'Sign in to send deliveries.' 
            : currentRole === 'rider' 
              ? 'Sign in to start earning.' 
              : 'Secure portal for platform administrators.'}
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <Input
            label="Phone number"
            type="tel"
            placeholder="08012345678"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            autoComplete="tel"
            required
          />
          <Input
            label="Password"
            type="password"
            placeholder="••••••••"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
          />

          {error && (
            <div className="text-sm text-red-500 bg-red-50 dark:bg-red-950 dark:text-red-300 border border-red-200 dark:border-red-900 rounded-btn px-3 py-2">
              {error}
            </div>
          )}

          <Button type="submit" loading={submitting} className="w-full">
            Sign in as {getRoleLabel(currentRole)}
          </Button>
        </form>

        {/* Hide portal switching and signup links for Admin */}
        {currentRole !== 'admin' && (
          <>
            <div className="mt-6 text-center border-t border-gray-100 dark:border-zinc-800 pt-4">
              <p className="text-sm text-gray-500 dark:text-gray-400">
                {currentRole === 'buyer' ? 'Are you a rider?' : 'Are you a customer?'}{' '}
                <Link to={`/login?role=${currentRole === 'buyer' ? 'rider' : 'buyer'}`} className="text-primary font-medium hover:underline">
                  Go to {currentRole === 'buyer' ? 'Rider' : 'Customer'} Login
                </Link>
              </p>
            </div>

            <p className="text-sm text-center text-gray-500 dark:text-gray-400 mt-4">
              Don't have an account?{' '}
              <Link to={`/signup?role=${currentRole}`} className="text-primary font-medium hover:underline">
                Sign up
              </Link>
            </p>
          </>
        )}
      </Card>
    </div>
  );
}