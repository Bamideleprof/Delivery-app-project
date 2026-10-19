import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { createOrder } from '@/api/orders';
import { extractErrorMessage } from '@/api/client';
import { ChevronLeft } from 'lucide-react';

const schema = z.object({
  pickup_address: z.string().min(5, "Address is too short"),
  dropoff_address: z.string().min(5, "Address is too short"),
  recipient_name: z.string().min(2, "Name is required"),
  recipient_phone: z.string().min(10, "Valid phone required"),
  item_description: z.string().min(3, "Description required"),
  item_size: z.enum(['small', 'medium', 'large']),
  proposed_price: z.string().refine(val => Number(val) >= 100, "Minimum price is ₦100"),
});

type FormValues = z.infer<typeof schema>;

export function CreateOrder() {
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);
  
  const { register, handleSubmit, formState: { errors, isSubmitting } } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { item_size: 'small', proposed_price: '1000' }
  });

  const onSubmit = async (data: FormValues) => {
    try {
      setServerError(null);
      const order = await createOrder(data);
      navigate(`/buyer/orders/${order.id}`);
    } catch (err) {
      setServerError(extractErrorMessage(err));
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-4 py-8">
      <button onClick={() => navigate(-1)} className="flex items-center text-sm text-gray-500 hover:text-primary mb-6">
        <ChevronLeft className="w-4 h-4 mr-1" /> Back
      </button>
      
      <Card>
        <h1 className="text-2xl font-bold mb-6">Create Delivery</h1>
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          
          <div className="space-y-4">
            <h2 className="font-semibold text-lg border-b pb-2 dark:border-zinc-800">Route</h2>
            <Input label="Pickup Address" placeholder="Where is the item now?" {...register('pickup_address')} error={errors.pickup_address?.message} />
            <Input label="Dropoff Address" placeholder="Where should it go?" {...register('dropoff_address')} error={errors.dropoff_address?.message} />
          </div>

          <div className="space-y-4 pt-4">
            <h2 className="font-semibold text-lg border-b pb-2 dark:border-zinc-800">Recipient</h2>
            <Input label="Recipient Name" placeholder="Who is receiving this?" {...register('recipient_name')} error={errors.recipient_name?.message} />
            <Input label="Recipient Phone" placeholder="08012345678" {...register('recipient_phone')} error={errors.recipient_phone?.message} />
          </div>

          <div className="space-y-4 pt-4">
            <h2 className="font-semibold text-lg border-b pb-2 dark:border-zinc-800">Item Details</h2>
            <Input label="Item Description" placeholder="e.g., A bag of clothes, Documents" {...register('item_description')} error={errors.item_description?.message} />
            
            <div>
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">Item Size</label>
              <select {...register('item_size')} className="w-full px-3.5 py-2.5 rounded-btn bg-white dark:bg-zinc-900 border border-gray-300 dark:border-zinc-700 text-gray-900 dark:text-gray-50 focus:ring-2 focus:ring-primary outline-none">
                <option value="small">Small (Envelope/Document)</option>
                <option value="medium">Medium (Backpack/Box)</option>
                <option value="large">Large (Big Bag/Box)</option>
              </select>
            </div>
          </div>

          <div className="space-y-4 pt-4">
            <h2 className="font-semibold text-lg border-b pb-2 dark:border-zinc-800">Payment</h2>
            <Input label="Proposed Delivery Fee (₦)" type="number" {...register('proposed_price')} error={errors.proposed_price?.message} />
          </div>

          {serverError && (
            <div className="text-sm text-red-500 bg-red-50 border border-red-200 rounded-btn p-3">
              {serverError}
            </div>
          )}

          <Button type="submit" size="lg" loading={isSubmitting} className="w-full mt-6">
            Create Request
          </Button>
        </form>
      </Card>
    </div>
  );
}