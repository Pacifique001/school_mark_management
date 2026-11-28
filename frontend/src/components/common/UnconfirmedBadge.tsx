import React from 'react';
import { AlertCircle } from 'lucide-react';

interface UnconfirmedBadgeProps {
  title?: string;
  className?: string;
}

export const UnconfirmedBadge: React.FC<UnconfirmedBadgeProps> = ({
  title = "Inferred default from legacy sheet. Awaiting official school sign-off.",
  className = "",
}) => {
  return (
    <span
      title={title}
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-300 shadow-xs cursor-help ${className}`}
    >
      <AlertCircle className="w-3.5 h-3.5 text-amber-500" />
      <span>Unconfirmed</span>
    </span>
  );
};
