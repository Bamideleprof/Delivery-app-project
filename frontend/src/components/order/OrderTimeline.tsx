// src/components/order/OrderTimeline.tsx
import { Check, Package, Truck, CheckCircle2 } from 'lucide-react';
import { cn } from '@/lib/cn';
import type { OrderStatus } from '@/types/order';

const steps: { status: OrderStatus; label: string; icon: React.ElementType }[] = [
  { status: 'paid', label: 'Order Placed', icon: Package },
  { status: 'picked_up', label: 'Picked Up', icon: Package },
  { status: 'in_transit', label: 'In Transit', icon: Truck },
  { status: 'delivered', label: 'Delivered', icon: CheckCircle2 },
];

export function OrderTimeline({ currentStatus }: { currentStatus: OrderStatus }) {
  // Determine the index of the current status
  const currentIndex = steps.findIndex((step) => step.status === currentStatus);
  
  // If the order is cancelled or failed, don't show the timeline
  if (['cancelled', 'failed', 'disputed'].includes(currentStatus)) {
    return null;
  }

  return (
    <div className="py-6 px-2">
      <div className="relative flex justify-between">
        {/* Background Line */}
        <div className="absolute top-4 left-0 w-full h-1 bg-gray-200 dark:bg-zinc-800 -z-10" />
        
        {/* Progress Line */}
        <div 
          className="absolute top-4 left-0 h-1 bg-primary transition-all duration-500 -z-10" 
          style={{ width: `${(Math.max(0, currentIndex) / (steps.length - 1)) * 100}%` }}
        />

        {steps.map((step, index) => {
          const isCompleted = index <= currentIndex;
          const isCurrent = index === currentIndex;
          const Icon = step.icon;

          return (
            <div key={step.status} className="flex flex-col items-center gap-2">
              <div 
                className={cn(
                  "w-8 h-8 rounded-full flex items-center justify-center border-2 transition-colors duration-300",
                  isCompleted 
                    ? "bg-primary border-primary text-white" 
                    : "bg-white dark:bg-zinc-950 border-gray-300 dark:border-zinc-700 text-gray-400"
                )}
              >
                {isCompleted && !isCurrent ? (
                  <Check className="w-4 h-4" />
                ) : (
                  <Icon className="w-4 h-4" />
                )}
              </div>
              <span className={cn(
                "text-[10px] sm:text-xs font-medium absolute mt-10",
                isCompleted ? "text-primary dark:text-primary" : "text-gray-500"
              )}>
                {step.label}
              </span>
            </div>
          );
        })}
      </div>
      <div className="h-8" /> {/* Spacer for absolute labels */}
    </div>
  );
}