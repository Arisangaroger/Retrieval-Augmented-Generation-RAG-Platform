import clsx from 'clsx';
import type { ReactNode } from 'react';

interface Props {
  children: ReactNode;
  className?: string;
}

export function Card({ children, className }: Props) {
  return <div className={clsx('glass-panel p-6', className)}>{children}</div>;
}
