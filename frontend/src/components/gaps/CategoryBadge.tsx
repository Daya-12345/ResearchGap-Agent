import React from 'react';
import type { ResearchGapCategory } from '../../types';

interface CategoryBadgeProps {
  category: ResearchGapCategory | string;
  className?: string;
}

const CATEGORY_CONFIG: Record<
  string,
  { bg: string; text: string; border: string; label: string }
> = {
  METHODOLOGICAL: {
    bg: 'bg-indigo-500/10',
    text: 'text-indigo-400',
    border: 'border-indigo-500/25',
    label: 'Methodological',
  },
  DATASET_EVALUATION: {
    bg: 'bg-emerald-500/10',
    text: 'text-emerald-400',
    border: 'border-emerald-500/25',
    label: 'Dataset & Evaluation',
  },
  RECURRING_LIMITATION: {
    bg: 'bg-amber-500/10',
    text: 'text-amber-400',
    border: 'border-amber-500/25',
    label: 'Recurring Limitation',
  },
  FUTURE_WORK_OPPORTUNITY: {
    bg: 'bg-violet-500/10',
    text: 'text-violet-400',
    border: 'border-violet-500/25',
    label: 'Future Work Opportunity',
  },
};

const DEFAULT_CONFIG = {
  bg: 'bg-slate-500/10',
  text: 'text-slate-400',
  border: 'border-slate-500/20',
  label: '',
};

export const CategoryBadge: React.FC<CategoryBadgeProps> = ({ category, className = '' }) => {
  const config = CATEGORY_CONFIG[category] || {
    ...DEFAULT_CONFIG,
    label: category
      .replace(/_/g, ' ')
      .replace(/\b\w/g, (c) => c.toUpperCase()),
  };

  return (
    <span
      className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium border transition-all duration-200 hover:scale-[1.03] ${config.bg} ${config.text} ${config.border} ${className}`}
    >
      {config.label}
    </span>
  );
};
