import React from 'react';
import { Clock, Loader2, CheckCircle2, AlertCircle, XCircle } from 'lucide-react';
import type { ProcessingStatus } from '../../types';

interface StatusBadgeProps {
  status: ProcessingStatus | string;
  className?: string;
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, className = '' }) => {
  const configs: Record<
    string,
    { bg: string; text: string; border: string; icon: React.ReactNode; label: string; pulse?: boolean; glow?: string }
  > = {
    PENDING: {
      bg: 'bg-slate-500/10',
      text: 'text-slate-400',
      border: 'border-slate-500/20',
      icon: <Clock className="h-3 w-3" />,
      label: 'Pending',
    },
    QUEUED: {
      bg: 'bg-indigo-500/10',
      text: 'text-indigo-400',
      border: 'border-indigo-500/25',
      icon: <Clock className="h-3 w-3" />,
      label: 'Queued',
      glow: 'shadow-[0_0_8px_rgba(99,102,241,0.15)]',
    },
    PROCESSING: {
      bg: 'bg-amber-500/10',
      text: 'text-amber-400',
      border: 'border-amber-500/25',
      icon: <Loader2 className="h-3 w-3 animate-spin" />,
      label: 'Processing',
      pulse: true,
      glow: 'shadow-[0_0_12px_rgba(245,158,11,0.15)]',
    },
    COMPLETED: {
      bg: 'bg-emerald-500/10',
      text: 'text-emerald-400',
      border: 'border-emerald-500/25',
      icon: <CheckCircle2 className="h-3 w-3" />,
      label: 'Completed',
    },
    PARTIALLY_COMPLETED: {
      bg: 'bg-amber-500/10',
      text: 'text-amber-300',
      border: 'border-amber-500/20',
      icon: <CheckCircle2 className="h-3 w-3" />,
      label: 'Partially Completed',
    },
    FAILED: {
      bg: 'bg-rose-500/10',
      text: 'text-rose-400',
      border: 'border-rose-500/25',
      icon: <AlertCircle className="h-3 w-3" />,
      label: 'Failed',
    },
    CANCELING: {
      bg: 'bg-amber-500/10',
      text: 'text-amber-400',
      border: 'border-amber-500/20',
      icon: <Loader2 className="h-3 w-3 animate-spin" />,
      label: 'Canceling...',
      pulse: true,
    },
    CANCELLED: {
      bg: 'bg-slate-500/10',
      text: 'text-slate-400',
      border: 'border-slate-500/20',
      icon: <XCircle className="h-3 w-3" />,
      label: 'Cancelled',
    },
  };

  const config = configs[status] || {
    bg: 'bg-slate-500/10',
    text: 'text-slate-400',
    border: 'border-slate-500/20',
    icon: null,
    label: status,
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium border transition-all duration-200 hover:scale-[1.03] ${config.bg} ${config.text} ${config.border} ${config.glow || ''} ${className}`}
    >
      {config.pulse && (
        <span className="relative flex h-1.5 w-1.5 mr-0.5">
          <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${status === 'PROCESSING' ? 'bg-amber-400' : 'bg-amber-400'}`} />
          <span className={`relative inline-flex rounded-full h-1.5 w-1.5 ${status === 'PROCESSING' ? 'bg-amber-400' : 'bg-amber-400'}`} />
        </span>
      )}
      {config.icon}
      <span>{config.label}</span>
    </span>
  );
};
