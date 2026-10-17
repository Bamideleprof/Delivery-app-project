import { useAuth } from '@/hooks/useAuth';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';

export function AdminDashboard() {
  const { user, logout } = useAuth();

  return (
    <div className="max-w-5xl mx-auto px-4 md:px-8 py-10 space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold">
            Admin — {user?.full_name}
          </h1>
          <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
            <Badge color="purple">Admin</Badge>
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={logout}>
          Log out
        </Button>
      </div>

      <Card>
        <p className="text-sm text-gray-500 dark:text-gray-400">
          Rider approvals, order management, and dispute queue coming in the next batch.
        </p>
      </Card>
    </div>
  );
}