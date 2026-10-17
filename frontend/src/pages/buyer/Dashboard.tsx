import { useAuth } from '@/hooks/useAuth';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';

export function BuyerDashboard() {
  const { user, wallet, logout } = useAuth();

  return (
    <div className="max-w-5xl mx-auto px-4 md:px-8 py-10 space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold">
            Welcome, {user?.full_name}
          </h1>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
            <Badge color="orange">Buyer</Badge>
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={logout}>
          Log out
        </Button>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <p className="text-sm text-gray-500 dark:text-gray-400 mb-1">
            Wallet balance
          </p>
          <p className="text-3xl font-bold">
            ₦{wallet ? Number(wallet.available_balance).toLocaleString() : '—'}
          </p>
        </Card>

        <Card>
          <p className="text-sm text-gray-500 dark:text-gray-400 mb-1">
            Pending
          </p>
          <p className="text-3xl font-bold">
            ₦{wallet ? Number(wallet.pending_balance).toLocaleString() : '—'}
          </p>
        </Card>
      </div>

      <Card>
        <p className="text-sm text-gray-500 dark:text-gray-400">
          Order creation, wallet top-up, and chat coming in the next batch.
        </p>
      </Card>
    </div>
  );
}