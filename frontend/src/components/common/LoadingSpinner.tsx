import React from 'react';

interface LoadingSpinnerProps {
  message?: string;
  size?: 'sm' | 'md' | 'lg';
}

export const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({
  message = 'Loading...',
  size = 'md',
}) => {
  const sizeClasses = {
    sm: { outer: 'h-8 w-8', inner: 'h-5 w-5', dot: 'h-1.5 w-1.5' },
    md: { outer: 'h-14 w-14', inner: 'h-9 w-9', dot: 'h-2 w-2' },
    lg: { outer: 'h-20 w-20', inner: 'h-13 w-13', dot: 'h-2.5 w-2.5' },
  };

  const s = sizeClasses[size];

  return (
    <div className="flex flex-col items-center justify-center py-12 px-4 text-slate-500 animate-fade-in">
      {/* Multi-ring orbital spinner */}
      <div className="relative mb-4">
        {/* Outer ring */}
        <div
          className={`${s.outer} rounded-full border-2 border-indigo-500/20 border-t-indigo-500 animate-spin`}
          style={{ animationDuration: '1.2s' }}
        />
        {/* Inner ring (reverse) */}
        <div
          className={`absolute inset-0 flex items-center justify-center`}
        >
          <div
            className={`${s.inner} rounded-full border-2 border-violet-500/15 border-b-violet-400 animate-spin`}
            style={{ animationDirection: 'reverse', animationDuration: '0.9s' }}
          />
        </div>
        {/* Center dot */}
        <div className="absolute inset-0 flex items-center justify-center">
          <div className={`${s.dot} rounded-full bg-indigo-400 animate-pulse`} />
        </div>
        {/* Ambient glow */}
        <div className="absolute inset-0 rounded-full bg-indigo-500/10 blur-xl" />
      </div>
      {message && <p className="text-sm font-medium text-slate-400">{message}</p>}
    </div>
  );
};
