import React, { useState } from 'react';
import { signup } from '@/api/auth';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { Button } from '@/components/ui/Button';

const PASSWORD_REGEX = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&#])[A-Za-z\d@$!%*?&#]{8,}$/;

export function Signup() {
  const navigate = useNavigate();
  const [formData, setFormData] = useState({
    full_name: '',
    email: '',
    phone: '',
    password: '',
    role: 'buyer' as 'buyer' | 'rider', 
  });
  const [loading, setLoading] = useState(false);

  // ✅ Using React.SyntheticEvent to avoid deprecation warnings
  const handleSubmit = async (e: React.SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();

    if (!PASSWORD_REGEX.test(formData.password)) {
      toast.error('Password must be 8+ chars, with an uppercase letter, a number, and a symbol.');
      return;
    }

    setLoading(true);
    try {
      // ✅ Prepare payload: send undefined if phone is empty
      const payload = {
        ...formData,
        phone: formData.phone.trim() || undefined,
      };

      await signup(payload);
      toast.success('Account created! Please log in.');
      navigate('/login');
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Signup failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4 max-w-md mx-auto p-4">
      <div>
        <label className="block text-sm font-medium mb-1">Full Name</label>
        <input
          type="text"
          className="w-full px-4 py-2 border rounded-lg dark:bg-zinc-900 dark:border-zinc-700"
          value={formData.full_name}
          onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
          required
        />
      </div>

      <div>
        <label className="block text-sm font-medium mb-1">Email Address</label>
        <input
          type="email"
          className="w-full px-4 py-2 border rounded-lg dark:bg-zinc-900 dark:border-zinc-700"
          value={formData.email}
          onChange={(e) => setFormData({ ...formData, email: e.target.value })}
          required
        />
      </div>

      <div>
        <label className="block text-sm font-medium mb-1">
          Phone Number <span className="text-gray-400 font-normal">(Optional)</span>
        </label>
        <input
          type="tel"
          placeholder="08012345678"
          className="w-full px-4 py-2 border rounded-lg dark:bg-zinc-900 dark:border-zinc-700"
          value={formData.phone}
          onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
          // ❌ Removed the 'required' attribute here
        />
      </div>

      <div>
        <label className="block text-sm font-medium mb-1">Password</label>
        <input
          type="password"
          className="w-full px-4 py-2 border rounded-lg dark:bg-zinc-900 dark:border-zinc-700"
          value={formData.password}
          onChange={(e) => setFormData({ ...formData, password: e.target.value })}
          required
        />
        <p className="text-xs text-gray-500 mt-1">Min 8 chars, 1 uppercase, 1 number, 1 symbol.</p>
      </div>

      <Button type="submit" loading={loading} className="w-full mt-6">
        {loading ? 'Creating account...' : 'Sign Up'}
      </Button>
    </form>
  );
}