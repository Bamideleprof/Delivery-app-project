import { forwardRef, type ButtonHTMLAttributes, type MouseEvent } from 'react';
import { Loader2 } from 'lucide-react';
import { cn } from '@/lib/cn';
import { vibrate } from '@/lib/haptics';

export type ButtonVariant = 'primary' | 'success' | 'danger' | 'ghost' | 'outline';
export type ButtonSize = 'sm' | 'md' | 'lg';

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
}

const variantStyles: Record<ButtonVariant, string> = {
  primary: 'bg-primary hover:bg-primary-hover active:bg-primary-active text-white shadow-sm hover:shadow-md',
  success: 'bg-success hover:bg-success-hover text-white shadow-sm hover:shadow-md',
  danger: 'bg-danger hover:brightness-90 text-white shadow-sm hover:shadow-md',
  ghost: 'bg-transparent hover:bg-gray-100 dark:hover:bg-zinc-800 text-gray-700 dark:text-gray-300',
  outline: 'border border-gray-300 dark:border-zinc-700 bg-white dark:bg-zinc-900 text-gray-900 dark:text-gray-50 hover:bg-gray-50 dark:hover:bg-zinc-800',
};

const sizeStyles: Record<ButtonSize, string> = {
  sm: 'px-3 py-1.5 text-sm',
  md: 'px-5 py-2.5 text-sm',
  lg: 'px-6 py-3 text-base',
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  (
    {
      variant = 'primary',
      size = 'md',
      loading = false,
      disabled,
      className,
      children,
      onClick,
      ...props
    },
    ref,
  ) => {
    // Handle the click with vibration
    const handleClick = (e: MouseEvent<HTMLButtonElement>) => {
      if (variant !== 'ghost' && variant !== 'outline' && !disabled && !loading) {
        vibrate(50); // Trigger haptic feedback
      }
      if (onClick) {
        onClick(e); // Safely call the passed onClick
      }
    };

    return (
      <button
        ref={ref}
        disabled={disabled || loading}
        onClick={handleClick}
        className={cn(
          'inline-flex items-center justify-center gap-2 font-semibold rounded-btn',
          'transition-all duration-150',
          'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2',
          'disabled:opacity-50 disabled:cursor-not-allowed',
          variantStyles[variant],
          sizeStyles[size],
          className,
        )}
        {...props}
      >
        {loading && <Loader2 className="w-4 h-4 animate-spin" />}
        {children}
      </button>
    );
  },
);

Button.displayName = 'Button';