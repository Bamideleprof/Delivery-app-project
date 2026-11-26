import { useState } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { Card } from '@/components/ui/Card';
import { Eye, EyeOff, Wallet } from 'lucide-react';

export function RiderEarnings() {
  const { wallet } = useAuth();
  const [show, setShow] = useState(true);

  const format = (val: string | number | undefined | null) =>
    show ? `₦${Number(val || 0).toLocaleString()}` : '₦••••••';

  return (
    <div className="max-w-4xl mx-auto px-4 md:px-8 py-8 space-y-6">
      <div className="flex items-center gap-2">
        <Wallet className="w-6 h-6 text-primary" />
        <h1 className="text-2xl font-bold">My Earnings</h1>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card className="bg-primary text-white border-0">
          <div className="flex justify-between items-center mb-2">
            <p className="text-sm opacity-80">Available for Withdrawal</p>
            <button onClick={() => setShow(!show)} aria-label="Toggle balance visibility">
              {show ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
            </button>
          </div>
          <p className="text-4xl font-bold">{format(wallet?.available_balance)}</p>
        </Card>

        <Card>
          <p className="text-sm text-gray-500 mb-2">Pending Clearance</p>
          <p className="text-4xl font-bold">{format(wallet?.pending_balance)}</p>
        </Card>
      </div>

      <Card>
        <p className="text-sm text-gray-500 mb-2">Lifetime Earnings</p>
        <p className="text-4xl font-bold">{format(wallet?.total_earned)}</p>
      </Card>
    </div>
  );
}