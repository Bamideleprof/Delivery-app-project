import React from 'react';
import { useAuth } from '@/hooks/useAuth';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient, extractErrorMessage } from '@/api/client';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { toast } from 'sonner';
import { User as UserIcon, Mail, Phone, Save, Loader2, ShieldCheck, Building2 } from 'lucide-react';
import type { User } from '@/types/user';

export function Profile() {
  const { user, updateUser } = useAuth();
  const queryClient = useQueryClient();

  // ✅ Modern React Query Mutation
  const mutation = useMutation({
    mutationFn: async (payload: Partial<User>) => {
      const { data } = await apiClient.patch<User>('/users/me', payload);
      return data;
    },
    onSuccess: (data) => {
      updateUser(data); // Instantly update Navbar via AuthContext
      queryClient.invalidateQueries({ queryKey: ['user'] }); // Invalidate cache
      toast.success('Profile updated successfully!');
    },
    onError: (error) => {
      toast.error(extractErrorMessage(error));
    },
  });

  if (!user) return null;

  const handleSubmit = (e: React.SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);
    
    const fullName = (formData.get('full_name') as string).trim();
    const bvn = (formData.get('bvn') as string).trim();
    const nin = (formData.get('nin') as string).trim();
    
    const accountNumber = (formData.get('account_number') as string).trim();
    const bankName = (formData.get('bank_name') as string).trim();
    const accountName = (formData.get('account_name') as string).trim();

    // Basic Validation
    if (bvn && bvn.length !== 11) return toast.error('BVN must be exactly 11 digits');
    if (nin && nin.length !== 11) return toast.error('NIN must be exactly 11 digits');
    
    // Bank Validation
    if (accountNumber && accountNumber.length !== 10) {
      return toast.error('Account number must be exactly 10 digits');
    }
    if (accountName && fullName) {
      const cleanAccountName = accountName.replace(/\s+/g, '').toLowerCase();
      const cleanFullName = fullName.replace(/\s+/g, '').toLowerCase();
      if (cleanAccountName !== cleanFullName) {
        return toast.error("Account name must exactly match your full name.");
      }
    }

    const payload = {
      full_name: fullName,
      email: formData.get('email') as string,
      phone: (formData.get('phone') as string).trim() || null, 
      bvn: bvn || null,
      nin: nin || null,
      bank_name: bankName || null,
      account_number: accountNumber || null,
      account_name: accountName || null,
    };

    mutation.mutate(payload);
  };

  // Get initials for the avatar
  const initials = user.full_name
    ? user.full_name.split(' ').map((n) => n[0]).join('').substring(0, 2).toUpperCase()
    : 'U';

  return (
    <div className="max-w-3xl mx-auto px-4 py-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold">My Profile</h1>
        <p className="text-gray-500 text-sm">Manage your personal, KYC, and payout information.</p>
      </div>

      <Card className="p-6 md:p-8">
        <div className="flex items-center gap-4 mb-8">
          <div className="w-20 h-20 rounded-full bg-primary/10 text-primary flex items-center justify-center text-2xl font-bold">
            {initials}
          </div>
          <div>
            <h2 className="text-lg font-semibold">{user.full_name}</h2>
            <span className="text-sm text-gray-500 capitalize">{user.role}</span>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* --- Basic Info --- */}
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium mb-1">Full Name</label>
              <div className="relative">
                <UserIcon className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                <Input
                  name="full_name"
                  defaultValue={user.full_name || ''}
                  className="pl-10"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">Email Address</label>
              <div className="relative">
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                <Input
                  name="email"
                  type="email"
                  defaultValue={user.email || ''}
                  className="pl-10"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium mb-1">
                Phone Number <span className="text-gray-400 font-normal">(Optional)</span>
              </label>
              <div className="relative">
                <Phone className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                <Input
                  name="phone"
                  type="tel"
                  defaultValue={user.phone || ''}
                  className="pl-10"
                  placeholder="08012345678"
                />
              </div>
            </div>
          </div>

          {/* --- KYC Section --- */}
          <div className="pt-6 border-t border-gray-100 dark:border-zinc-800">
            <h3 className="font-semibold flex items-center gap-2 mb-1">
              <ShieldCheck className="w-5 h-5 text-primary" /> 
              KYC Information
            </h3>
            <p className="text-xs text-gray-500 mb-4">Required to fund your wallet and verify your identity.</p>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-1">
                  BVN <span className="text-gray-400 font-normal">(Optional)</span>
                </label>
                <Input 
                  name="bvn"
                  type="text" 
                  maxLength={11}
                  placeholder="11 digits"
                  defaultValue={user.bvn || ''}
                  onInput={(e: React.FormEvent<HTMLInputElement>) => {
                    e.currentTarget.value = e.currentTarget.value.replace(/\D/g, '');
                  }}
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1">
                  NIN <span className="text-gray-400 font-normal">(Optional)</span>
                </label>
                <Input 
                  name="nin"
                  type="text" 
                  maxLength={11}
                  placeholder="11 digits"
                  defaultValue={user.nin || ''}
                  onInput={(e: React.FormEvent<HTMLInputElement>) => {
                    e.currentTarget.value = e.currentTarget.value.replace(/\D/g, '');
                  }}
                />
              </div>
            </div>
          </div>

          {/* --- Payout Details --- */}
          <div className="pt-6 border-t border-gray-100 dark:border-zinc-800">
            <h3 className="font-semibold flex items-center gap-2 mb-1">
              <Building2 className="w-5 h-5 text-primary" /> 
              Payout Details
            </h3>
            <p className="text-xs text-gray-500 mb-4">
              Required to withdraw your earnings to your bank account.
            </p>
            
            <div className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-1">Bank Name</label>
                  <Input 
                    name="bank_name"
                    type="text" 
                    placeholder="e.g. Guaranty Trust Bank"
                    defaultValue={user.bank_name || ''}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Account Number</label>
                  <Input 
                    name="account_number"
                    type="text" 
                    maxLength={10}
                    placeholder="10 digits"
                    defaultValue={user.account_number || ''}
                    onInput={(e: React.FormEvent<HTMLInputElement>) => {
                      e.currentTarget.value = e.currentTarget.value.replace(/\D/g, '');
                    }}
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium mb-1">Account Name</label>
                <Input 
                  name="account_name"
                  type="text" 
                  placeholder="Must match your full name"
                  defaultValue={user.account_name || user.full_name || ''}
                />
                <p className="text-[11px] text-amber-600 dark:text-amber-500 mt-1">
                  ⚠️ Must exactly match your full name: <strong>{user.full_name}</strong>
                </p>
              </div>
            </div>
          </div>

          <div className="pt-6 border-t border-gray-100 dark:border-zinc-800">
            <Button type="submit" className="w-full sm:w-auto gap-2" disabled={mutation.isPending}>
              {mutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}
              Save Changes
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}