import { useState, useRef, type ChangeEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { toast } from 'sonner';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Button } from '@/components/ui/Button';
import { createOrder, parseAddressFromImage, suggestPrice } from '@/api/orders';
import { extractErrorMessage } from '@/api/client';
import { ChevronLeft, Sparkles, Loader2 } from 'lucide-react';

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
  const [isScanning, setIsScanning] = useState(false);
  const [suggesting, setSuggesting] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  
  const { register, handleSubmit, setValue, watch, formState: { errors, isSubmitting } } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { item_size: 'small', proposed_price: '1000' }
  });

  const handleSuggestPrice = async () => {
    const pickup = watch('pickup_address');
    const dropoff = watch('dropoff_address');
    const size = watch('item_size');

    if (!pickup || !dropoff) {
      toast.error('Please enter pickup and dropoff addresses first.');
      return;
    }

    try {
      setSuggesting(true);
      const res = await suggestPrice({
        pickup_address: pickup,
        dropoff_address: dropoff,
        item_size: size
      });
      
      setValue('proposed_price', res.suggested_price.toString());
      toast.success('AI suggested a fair price!');
    } catch (err) {
      toast.error('Failed to get AI price suggestion.');
    } finally {
      setSuggesting(false);
    }
  };

  const onSubmit = async (data: FormValues) => {
    try {
      const order = await createOrder(data);
      toast.success('Order created successfully!');
      navigate(`/buyer/orders/${order.id}`);
    } catch (err) {
      toast.error(extractErrorMessage(err));
    }
  };

  const handleImageUpload = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    try {
      setIsScanning(true);
      toast.loading('Scanning image with AI...', { id: 'scan' });
      
      const data = await parseAddressFromImage(file);
      
      // Auto-fill the form
      if (data.recipient_name) setValue('recipient_name', data.recipient_name);
      if (data.recipient_phone) setValue('recipient_phone', data.recipient_phone);
      if (data.dropoff_address) setValue('dropoff_address', data.dropoff_address);

      toast.success('Address extracted successfully!', { id: 'scan' });
    } catch (err) {
      toast.error('Could not read the image. Please try typing manually.', { id: 'scan' });
    } finally {
      setIsScanning(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  return (
    <div className="max-w-2xl mx-auto px-4 py-8">
      <button onClick={() => navigate(-1)} className="flex items-center text-sm text-gray-500 hover:text-primary mb-6">
        <ChevronLeft className="w-4 h-4 mr-1" /> Back
      </button>
      
      <Card>
        <div className="flex justify-between items-start mb-6">
          <h1 className="text-2xl font-bold">Create Delivery</h1>
          
          {/* Magic Scanner Button */}
          <div>
            <input 
              type="file" 
              accept="image/*" 
              className="hidden" 
              ref={fileInputRef}
              onChange={handleImageUpload}
            />
            <Button 
              variant="outline" 
              size="sm" 
              onClick={() => fileInputRef.current?.click()}
              disabled={isScanning}
              className="gap-2 text-primary border-primary/30 hover:bg-primary-light"
            >
              {isScanning ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              {isScanning ? 'Scanning...' : 'Scan Chat Image'}
            </Button>
          </div>
        </div>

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

          <div className="pt-4 border-t border-gray-100 dark:border-zinc-800">
           <label className="block text-sm font-medium mb-1">Schedule for later <span className="text-gray-400 font-normal">(Optional)</span></label>
           <Input 
             type="datetime-local" 
             name="scheduled_for" 
             className="w-full"
           />
           <p className="text-xs text-gray-500 mt-1">Leave blank for immediate delivery.</p>
         </div>

          {/* UPDATED PAYMENT SECTION */}
          <div className="space-y-4 pt-4">
            <h2 className="font-semibold text-lg border-b pb-2 dark:border-zinc-800">Payment</h2>
            
            <div className="flex gap-2 items-end">
              <div className="flex-1">
                <Input label="Proposed Delivery Fee (₦)" type="number" {...register('proposed_price')} error={errors.proposed_price?.message} />
              </div>
              <Button 
                type="button" 
                variant="outline" 
                onClick={handleSuggestPrice}
                disabled={suggesting}
                className="mb-0.5 border-primary/30 text-primary hover:bg-primary-light whitespace-nowrap"
              >
                {suggesting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4 mr-2" />}
                Suggest
              </Button>
            </div>
          </div>

          <Button type="submit" size="lg" loading={isSubmitting} className="w-full mt-6">
            Create Request
          </Button>
        </form>
      </Card>
    </div>
  );
}