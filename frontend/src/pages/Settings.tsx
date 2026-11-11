import { useState } from 'react';
import { updatePassword } from '@/api/users';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { toast } from 'sonner';

const PASSWORD_REGEX = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&#])[A-Za-z\d@$!%*?&#]{8,}$/;

export function Settings() {
  const [saving, setSaving] = useState(false);
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (newPassword !== confirmPassword) {
      return toast.error('New passwords do not match');
    }
    if (!PASSWORD_REGEX.test(newPassword)) {
      return toast.error('Password must be 8+ chars, with uppercase, number, and symbol.');
    }

    setSaving(true);
    try {
      await updatePassword({ current_password: currentPassword, new_password: newPassword });
      toast.success('Password changed successfully');
      setCurrentPassword(''); setNewPassword(''); setConfirmPassword('');
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to change password');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto p-4 md:p-8 space-y-6">
      <h1 className="text-2xl font-bold">Settings</h1>
      
      <Card className="p-6">
        <h2 className="text-lg font-semibold mb-4">Change Password</h2>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1">Current Password</label>
            <input 
              type="password" 
              className="w-full px-4 py-2 border rounded-lg dark:bg-zinc-900 dark:border-zinc-700" 
              value={currentPassword} onChange={e => setCurrentPassword(e.target.value)} required
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">New Password</label>
            <input 
              type="password" 
              className="w-full px-4 py-2 border rounded-lg dark:bg-zinc-900 dark:border-zinc-700" 
              value={newPassword} onChange={e => setNewPassword(e.target.value)} required
            />
          </div>
          <div>
            <label className="block text-sm font-medium mb-1">Confirm New Password</label>
            <input 
              type="password" 
              className="w-full px-4 py-2 border rounded-lg dark:bg-zinc-900 dark:border-zinc-700" 
              value={confirmPassword} onChange={e => setConfirmPassword(e.target.value)} required
            />
          </div>
          <Button type="submit" loading={saving} className="w-full mt-4">Update Password</Button>
        </form>
      </Card>
    </div>
  );
}