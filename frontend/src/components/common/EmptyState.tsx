import React from 'react';
import { FolderOpen } from 'lucide-react';

interface EmptyStateProps {
  icon?: React.ReactNode;
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon = <FolderOpen className="h-12 w-12 text-slate-500" />,
  title,
  description,
  actionLabel,
  onAction,
}) => {
  return (
    <div className="flex flex-col items-center justify-center p-10 text-center border-2 border-dashed border-slate-800/80 rounded-xl glass-card animate-fade-in-up">
      <div className="p-4 bg-slate-800/60 border border-slate-700/50 rounded-full shadow-lg mb-5 animate-float">
        {icon}
      </div>
      <h3 className="text-base font-semibold text-white mb-1.5 font-heading">{title}</h3>
      <p className="text-sm text-slate-400 max-w-sm mb-6 leading-relaxed">{description}</p>
      {actionLabel && onAction && (
        <button
          onClick={onAction}
          className="inline-flex items-center px-5 py-2.5 gradient-btn text-white text-xs font-semibold rounded-lg"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
};
