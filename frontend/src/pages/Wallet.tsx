import { useEffect, useState } from 'react';
import { useAuth } from '@/hooks/useAuth';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { getTransactions, initiateTopup } from '@/api/wallet';
import type { WalletTransaction, ReservedAccount } from '@/types/wallet';
import { format } from 'date-fns';
import { ArrowDownLeft, ArrowUpRight, Copy, Check, Wallet as WalletIcon, X } from 'lucide-react';
import { cn } from '@/lib/cn';
import { toast } from 'sonner';
import { extractErrorMessage } from '@/api/client';

export function Wallet() {
  const { wallet, refreshWallet } = useAuth();
  
  const [transactions, setTransactions] = useState<WalletTransaction[]>([]);
  const [loading, setLoading] = useState(true);
  
  // Top-up state
  const [showTopupModal, setShowTopupModal] = useState(false);
  const [reservedAccount, setReservedAccount] = useState<ReservedAccount | null>(null);
  const [topupLoading, setTopupLoading] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    // Refresh balance and fetch transactions on mount
    refreshWallet();
    getTransactions()
      .then(setTransactions)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [refreshWallet]);

  const handleTopup = async () => {
    try {
      setTopupLoading(true);
      const account = await initiateTopup();
      setReservedAccount(account);
      setShowTopupModal(true);
    } catch (err: any) {
      toast.error(extractErrorMessage(err));
    } finally {
      setTopupLoading(false);
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="max-w-3xl mx-auto px-4 md:px-8 py-10 space-y-8">
      <h1 className="text-2xl md:text-3xl font-bold">My Wallet</h1>

      {/* Balance Cards */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card className="bg-primary text-white border-0 shadow-md">
          <p className="text-white/80 text-sm mb-1">Available Balance</p>
          <p className="text-4xl font-bold mb-4">
            ₦{wallet ? Number(wallet.available_balance).toLocaleString() : '—'}
          </p>
          <Button 
            variant="outline" 
            size="sm" 
            onClick={handleTopup} 
            loading={topupLoading}
            className="bg-white/10 hover:bg-white/20 text-white border-0"
          >
            Fund Wallet
          </Button>
        </Card>

        <Card>
          <p className="text-gray-500 dark:text-gray-400 text-sm mb-1">Pending Balance</p>
          <p className="text-4xl font-bold text-gray-900 dark:text-gray-50 mb-4">
            ₦{wallet ? Number(wallet.pending_balance).toLocaleString() : '—'}
          </p>
          <p className="text-xs text-gray-500">Held until delivery is confirmed.</p>
        </Card>
      </div>

      {/* Transaction History */}
      <div>
        <h2 className="text-xl font-bold mb-4">Recent Transactions</h2>
        {loading ? (
          <p className="text-gray-500">Loading...</p>
        ) : transactions.length === 0 ? (
          <Card className="text-center py-10">
            <p className="text-gray-500">No transactions yet.</p>
          </Card>
        ) : (
          <Card className="p-0 overflow-hidden">
            <ul className="divide-y divide-gray-100 dark:divide-zinc-800">
              {transactions.map((tx) => {
                const isCredit = Number(tx.amount) > 0;
                return (
                  <li key={tx.id} className="p-4 flex items-center justify-between hover:bg-gray-50 dark:hover:bg-zinc-800/50 transition-colors">
                    <div className="flex items-center gap-3">
                      <div className={cn(
                        "w-10 h-10 rounded-full flex items-center justify-center shrink-0",
                        isCredit ? "bg-green-100 text-green-600 dark:bg-green-950 dark:text-green-400" : "bg-gray-100 text-gray-600 dark:bg-zinc-800 dark:text-gray-400"
                      )}>
                        {isCredit ? <ArrowDownLeft className="w-5 h-5" /> : <ArrowUpRight className="w-5 h-5" />}
                      </div>
                      <div>
                        <p className="font-medium text-sm">{tx.description || tx.type.replace(/_/g, ' ').toUpperCase()}</p>
                        <p className="text-xs text-gray-500">{format(new Date(tx.created_at), 'MMM d, yyyy • h:mm a')}</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className={cn("font-semibold", isCredit ? "text-green-600 dark:text-green-400" : "")}>
                        {isCredit ? '+' : ''}{Number(tx.amount).toLocaleString('en-NG', { style: 'currency', currency: 'NGN' })}
                      </p>
                      <p className="text-xs text-gray-500">Bal: ₦{Number(tx.balance_after).toLocaleString()}</p>
                    </div>
                  </li>
                );
              })}
            </ul>
          </Card>
        )}
      </div>

      {/* Top Up Modal */}
      {showTopupModal && reservedAccount && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
          <Card className="w-full max-w-md relative animate-in fade-in zoom-in-95 duration-200">
            <button 
              onClick={() => setShowTopupModal(false)}
              className="absolute top-4 right-4 text-gray-400 hover:text-gray-600 dark:hover:text-gray-200"
            >
              <X className="w-5 h-5" />
            </button>
            
            <div className="text-center pt-4">
              <div className="w-12 h-12 bg-primary-light text-primary rounded-full flex items-center justify-center mx-auto mb-4">
                <WalletIcon className="w-6 h-6" />
              </div>
              <h3 className="text-xl font-bold mb-1">Fund your Wallet</h3>
              <p className="text-sm text-gray-500 mb-6">
                Transfer any amount to this virtual account. Your wallet will be credited automatically.
              </p>

              <div className="bg-gray-50 dark:bg-zinc-900 border border-gray-100 dark:border-zinc-800 rounded-lg p-4 text-left space-y-3 mb-6">
                <div>
                  <p className="text-xs text-gray-500 mb-0.5">Bank Name</p>
                  <p className="font-semibold">{reservedAccount.bank_name}</p>
                </div>
                <div>
                  <p className="text-xs text-gray-500 mb-0.5">Account Number</p>
                  <div className="flex items-center justify-between">
                    <p className="font-mono text-lg font-bold tracking-wider">{reservedAccount.account_number}</p>
                    <button 
                      onClick={() => copyToClipboard(reservedAccount.account_number)}
                      className="text-primary hover:text-primary-hover p-2"
                    >
                      {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                    </button>
                  </div>
                </div>
                <div>
                  <p className="text-xs text-gray-500 mb-0.5">Account Name</p>
                  <p className="font-semibold">{reservedAccount.account_name}</p>
                </div>
              </div>

              <Button className="w-full" onClick={() => setShowTopupModal(false)}>
                Done
              </Button>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}