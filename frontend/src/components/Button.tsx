import clsx from 'clsx';
import type { ReactNode } from 'react';

interface Props {
  children: ReactNode;
  className?: string;
  onClick?: () => void;
  variant?: 'primary' | 'secondary' | 'danger' | 'ghost';
  disabled?: boolean;
  type?: 'button' | 'submit';
}

export function Button({
  children,
  className,
  onClick,
  variant = 'primary',
  disabled,
  type = 'button',
}: Props) {
  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={clsx(
        'inline-flex items-center justify-center gap-2 px-4 py-2.5 font-medium rounded-xl transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed',
        variant === 'primary' && 'btn-primary',
        variant === 'secondary' && 'btn-secondary',
        variant === 'danger' &&
          'bg-red-600/20 hover:bg-red-600/30 text-red-400 border border-red-800',
        variant === 'ghost' && 'hover:bg-slate-800 text-slate-400 hover:text-slate-200',
        className
      )}
    >
      {children}
    </button>
  );
}
