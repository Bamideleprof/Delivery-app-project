import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input'; // ✅ Import our custom Input
import { toast } from 'sonner';
import { extractErrorMessage } from '@/api/client';

const PASSWORD_REGEX = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&#])[A-Za-z\d@$!%*?&#]{8,}$/;

export function Signup() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { signup } = useAuth();
  
  const roleParam = searchParams.get('role');
  const role = (roleParam === 'rider' ? 'rider' : 'buyer') as 'buyer' | 'rider';

  const [formData, setFormData] = useState({
    full_name: '',
    email: '',
    phone: '',
    password: '',
    role,
  });
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();

    if (!PASSWORD_REGEX.test(formData.password)) {
      toast.error('Password must be 8+ chars, with an uppercase letter, a number, and a symbol.');
      return;
    }

    setLoading(true);
    try {
      const payload = {
        ...formData,
        phone: formData.phone.trim() || undefined,
      };
      
      await signup(payload);
      toast.success('Account created! Welcome.');
      navigate(role === 'rider' ? '/rider' : '/buyer');
    } catch (err) {
      toast.error(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-zinc-950 p-4">
      <div className="max-w-md w-full bg-white dark:bg-zinc-900 rounded-2xl shadow-xl p-8">
        <div className="text-center mb-8">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            Sign up as a {role === 'rider' ? 'Rider' : 'Customer'}
          </h1>
          <p className="text-gray-500 mt-2">
            Already have an account?{' '}
            <Link to={`/login?role=${role}`} className="text-primary font-medium hover:underline">
              Log in
            </Link>
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          <Input
            label="Full Name"
            placeholder="John Doe"
            value={formData.full_name}
            onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
            required
          />

          <Input
            label="Email Address"
            type="email"
            placeholder="name@example.com"
            value={formData.email}
            onChange={(e) => setFormData({ ...formData, email: e.target.value })}
            required
          />

          <Input
            label="Phone Number (Optional)"
            type="tel"
            placeholder="08012345678"
            value={formData.phone}
            onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
          />

          {/* ✅ This is now using our custom <Input> component! */}
          <Input
            label="Password"
            type="password"
            placeholder="••••••••"
            value={formData.password}
            onChange={(e) => setFormData({ ...formData, password: e.target.value })}
            required
            hint="Min 8 chars, 1 uppercase, 1 number, 1 symbol."
          />

          <Button type="submit" loading={loading} className="w-full mt-6">
            Sign Up
          </Button>
        </form>
      </div>
    </div>
  );
}