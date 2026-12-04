import React from 'react';
import { AlertCircle, AlertTriangle, CheckCircle2, RefreshCw } from 'lucide-react';

interface AlertBannerProps {
  type?: 'error' | 'warning' | 'success';
  title?: string;
  message: string;
  onRetry?: () => void;
}

export const AlertBanner: React.FC<AlertBannerProps> = ({
  type = 'error',
  title,
  message,
  onRetry,
}) => {
  const styles = {
    error: {
      bg: 'bg-rose-500/8 border-l-4 border-l-rose-500 border-y border-r border-y-rose-500/15 border-r-rose-500/15 text-rose-200',
      icon: <AlertCircle className="h-5 w-5 text-rose-400 flex-shrink-0 mt-0.5" />,
      button: 'bg-rose-500/15 hover:bg-rose-500/25 text-rose-300 border border-rose-500/20',
      titleColor: 'text-rose-300',
    },
    warning: {
      bg: 'bg-amber-500/8 border-l-4 border-l-amber-500 border-y border-r border-y-amber-500/15 border-r-amber-500/15 text-amber-200',
      icon: <AlertTriangle className="h-5 w-5 text-amber-400 flex-shrink-0 mt-0.5" />,
      button: 'bg-amber-500/15 hover:bg-amber-500/25 text-amber-300 border border-amber-500/20',
      titleColor: 'text-amber-300',
    },
    success: {
      bg: 'bg-emerald-500/8 border-l-4 border-l-emerald-500 border-y border-r border-y-emerald-500/15 border-r-emerald-500/15 text-emerald-200',
      icon: <CheckCircle2 className="h-5 w-5 text-emerald-400 flex-shrink-0 mt-0.5" />,
      button: 'bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-300 border border-emerald-500/20',
      titleColor: 'text-emerald-300',
    },
  };

  const style = styles[type];

  return (
    <div className={`p-4 rounded-lg ${style.bg} my-4 animate-slide-down`}>
      <div className="flex items-start gap-3">
        {style.icon}
        <div className="flex-1 min-w-0">
          {title && <h4 className={`font-semibold text-sm mb-1 ${style.titleColor}`}>{title}</h4>}
          <p className="text-sm leading-relaxed break-words opacity-90">{message}</p>
        </div>
        {onRetry && (
          <button
            onClick={onRetry}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all duration-200 hover-lift-sm ${style.button}`}
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Retry
          </button>
        )}
      </div>
    </div>
  );
};
