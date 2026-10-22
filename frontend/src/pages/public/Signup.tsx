import { useState, type SyntheticEvent } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Card } from '@/components/ui/Card';
import { useAuth } from '@/hooks/useAuth';
import { extractErrorMessage } from '@/api/client';
import { dashboardForRole } from '@/components/auth/ProtectedRoute';
import { getRoleLabel } from '@/lib/constants';

type SignupRole = 'buyer' | 'rider';

export function Signup() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { signup } = useAuth();

  const urlRole = searchParams.get('role') as SignupRole | null;
  // If no role is in the URL, default to 'buyer'
  const currentRole = urlRole === 'rider' ? 'rider' : 'buyer';

  const [fullName, setFullName] = useState('');
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [email, setEmail] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: SyntheticEvent<HTMLFormElement>): Promise<void> {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const user = await signup({
        phone,
        full_name: fullName,
        password,
        role: currentRole,
        email: email || undefined,
      });
      navigate(dashboardForRole(user.role), { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-10">
      <Card className="w-full max-w-md">
        
        <h1 className="text-2xl font-bold mb-1">
          Create {getRoleLabel(currentRole)} Account
        </h1>
        <p className="text-sm text-gray-500 dark:text-gray-400 mb-6">
          It takes less than a minute.
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <Input label="Full name" placeholder="John Doe" value={fullName} onChange={(e) => setFullName(e.target.value)} required />
          <Input label="Phone number" type="tel" placeholder="08012345678" value={phone} onChange={(e) => setPhone(e.target.value)} autoComplete="tel" required />
          <Input label="Email (optional)" type="email" placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} />
          <Input label="Password" type="password" placeholder="At least 8 characters" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" required />

          {error && (
            <div className="text-sm text-red-500 bg-red-50 dark:bg-red-950 dark:text-red-300 border border-red-200 dark:border-red-900 rounded-btn px-3 py-2">
              {error}
            </div>
          )}

          <Button type="submit" loading={submitting} className="w-full">
            Create {getRoleLabel(currentRole)} Account
          </Button>
        </form>

        {/* Text link to switch portals instead of a toggle */}
        <div className="mt-6 text-center border-t border-gray-100 dark:border-zinc-800 pt-4">
          <p className="text-sm text-gray-500 dark:text-gray-400">
            {currentRole === 'buyer' ? 'Want to earn instead?' : 'Need to send a package?'}{' '}
            <Link to={`/signup?role=${currentRole === 'buyer' ? 'rider' : 'buyer'}`} className="text-primary font-medium hover:underline">
              Sign up as a {currentRole === 'buyer' ? 'Rider' : 'Customer'}
            </Link>
          </p>
        </div>

        <p className="text-sm text-center text-gray-500 dark:text-gray-400 mt-4">
          Already have an account?{' '}
          <Link to={`/login?role=${currentRole}`} className="text-primary font-medium hover:underline">
            Sign in
          </Link>
        </p>
      </Card>
    </div>
  );
}