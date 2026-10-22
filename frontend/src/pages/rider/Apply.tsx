import { useState, type SyntheticEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { applyAsRider } from '@/api/riders';
import { extractErrorMessage } from '@/api/client';
import type { RiderApplyPayload } from '@/types/rider'; // Import the strict type

export function RiderApply() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);

  // Use the strict RiderApplyPayload type for the state
  const [form, setForm] = useState<RiderApplyPayload>({
    id_type: 'nin',
    id_number: '',
    id_photo_url: 'https://example.com/nin.jpg',
    selfie_url: 'https://example.com/selfie.jpg',
    bike_plate_number: '',
    bike_photo_url: 'https://example.com/bike.jpg',
    has_drivers_license: false,
  });

  // Use SyntheticEvent<HTMLFormElement> instead of the deprecated FormEvent
  const handleSubmit = async (e: SyntheticEvent<HTMLFormElement>) => {
    e.preventDefault();
    try {
      setLoading(true);
      await applyAsRider(form);
      toast.success('Application submitted successfully!');
      navigate('/rider'); 
    } catch (err) {
      toast.error(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-xl mx-auto px-4 py-10">
      <Card>
        <h1 className="text-2xl font-bold mb-2">Rider Application</h1>
        <p className="text-gray-500 mb-6 text-sm">Submit your details for verification.</p>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-1.5">ID Type</label>
            <select 
              value={form.id_type} 
              onChange={(e) => setForm({ ...form, id_type: e.target.value as RiderApplyPayload['id_type'] })}
              className="w-full px-3.5 py-2.5 rounded-btn border border-gray-300 dark:border-zinc-700 bg-white dark:bg-zinc-900"
            >
              <option value="nin">NIN (National ID)</option>
              <option value="voters_card">Voter's Card</option>
              <option value="drivers_license">Driver's License</option>
              <option value="passport">Passport</option>
            </select>
          </div>

          <Input 
            label="ID Number" 
            required 
            value={form.id_number} 
            onChange={(e) => setForm({ ...form, id_number: e.target.value })} 
          />
          
          <Input 
            label="Bike Plate Number" 
            required 
            placeholder="e.g. EKY-123-AB"
            value={form.bike_plate_number} 
            onChange={(e) => setForm({ ...form, bike_plate_number: e.target.value })} 
          />

          <div className="p-4 bg-gray-50 dark:bg-zinc-800 rounded-lg space-y-2 text-sm text-gray-500">
            <p>📸 File uploads (NIN photo, Selfie, Bike photo) are simulated for this MVP.</p>
          </div>

          <label className="flex items-center gap-2 mt-4">
            <input 
              type="checkbox" 
              checked={form.has_drivers_license} 
              onChange={(e) => setForm({ ...form, has_drivers_license: e.target.checked })}
              className="w-4 h-4 text-primary rounded border-gray-300 focus:ring-primary"
            />
            <span className="text-sm text-gray-700 dark:text-gray-300">I have a valid Driver's License</span>
          </label>

          <Button type="submit" loading={loading} className="w-full mt-6">
            Submit Application
          </Button>
        </form>
      </Card>
    </div>
  );
}