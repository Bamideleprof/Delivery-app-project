// src/pages/public/Signup.tsx
import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Card } from '@/components/ui/Card';
import { toast } from 'sonner';
import { extractErrorMessage } from '@/api/client';
import { ShoppingBag, Bike, ArrowRight } from 'lucide-react';

const PASSWORD_REGEX = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&#])[A-Za-z\d@$!%*?&#]{8,}$/;

export function Signup() {
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const { signup } = useAuth();
  
  const roleParam = searchParams.get('role');
  const role = (roleParam === 'rider' ? 'rider' : 'buyer') as 'buyer' | 'rider';

  // Hooks must be called before any conditional returns
  const [formData, setFormData] = useState({
    full_name: '',
    email: '',
    phone: '',
    password: '',
    role,
  });
  const [loading, setLoading] = useState(false);

  // ✅ NEW: Show selection screen if no role in URL
  if (!roleParam) {
    return (
      <div className="min-h-screen flex items-center justify-center px-4 py-10 bg-gray-50 dark:bg-zinc-950">
        <Card className="w-full max-w-md p-8">
          <h1 className="text-2xl font-bold mb-2 text-center text-gray-900 dark:text-white">Create an Account</h1>
          <p className="text-gray-500 text-center mb-8">How do you want to use Delivery App?</p>
          
          <div className="space-y-4">
            <button
              onClick={() => setSearchParams({ role: 'buyer' })}
              className="w-full flex items-center justify-between p-4 rounded-xl border-2 border-transparent bg-white dark:bg-zinc-900 shadow-sm hover:border-primary transition-all text-left group"
            >
              <div className="flex items-center gap-4">
                <div className="w-12 h-12 rounded-full bg-primary/10 flex items-center justify-center text-primary group-hover:bg-primary group-hover:text-white transition-colors">
                  <ShoppingBag className="w-6 h-6" />
                </div>
                <div>
                  <h3 className="font-bold text-gray-900 dark:text-white">I'm a Customer</h3>
                  <p className="text-sm text-gray-500">I need to send packages</p>
                </div>
              </div>
              <ArrowRight className="w-5 h-5 text-gray-400 group-hover:text-primary transition-colors" />
            </button>

            <button
              onClick={() => setSearchParams({ role: 'rider' })}
              className="w-full flex items-center justify-between p-4 rounded-xl border-2 border-transparent bg-white dark:bg-zinc-900 shadow-sm hover:border-primary transition-all text-left group"
            >
              <div className="flex items-center gap-4">
                <div className="w-12 h-12 rounded-full bg-primary/10 flex items-center justify-center text-primary group-hover:bg-primary group-hover:text-white transition-colors">
                  <Bike className="w-6 h-6" />
                </div>
                <div>
                  <h3 className="font-bold text-gray-900 dark:text-white">I'm a Rider</h3>
                  <p className="text-sm text-gray-500">I want to deliver and earn</p>
                </div>
              </div>
              <ArrowRight className="w-5 h-5 text-gray-400 group-hover:text-primary transition-colors" />
            </button>
          </div>

          <p className="text-sm text-center text-gray-500 mt-8">
            Already have an account?{' '}
            <Link to="/login" className="text-primary font-medium hover:underline">
              Log in
            </Link>
          </p>
        </Card>
      </div>
    );
  }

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
            Sign Up as {role === 'rider' ? 'Rider' : 'Customer'}
          </Button>
        </form>
        
        <div className="mt-6 text-center border-t border-gray-100 dark:border-zinc-800 pt-4">
          <button 
            type="button" 
            onClick={() => setSearchParams({})} 
            className="text-sm text-gray-500 hover:text-primary transition-colors"
          >
            ← Go back to role selection
          </button>
        </div>
      </div>
    </div>
  );
}