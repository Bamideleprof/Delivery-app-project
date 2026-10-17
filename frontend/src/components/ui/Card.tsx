import type { HTMLAttributes } from 'react';
import { cn } from '@/lib/cn';

export type CardProps = HTMLAttributes<HTMLDivElement>;

export function Card({ className, children, ...props }: CardProps) {
  return (
    <div
      className={cn(
        'bg-white dark:bg-zinc-900',
        'border border-gray-200 dark:border-zinc-800',
        'rounded-card p-5 shadow-sm',
        className,
      )}
      {...props}
    >
      {children}
    </div>
  );
}