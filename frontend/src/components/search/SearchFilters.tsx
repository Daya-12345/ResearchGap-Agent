import React from 'react';
import { SlidersHorizontal } from 'lucide-react';

interface SearchFiltersProps {
  topK: number;
  onTopKChange: (value: number) => void;
  scoreThreshold: number | null;
  onScoreThresholdChange: (value: number | null) => void;
  disabled?: boolean;
}

const TOP_K_OPTIONS = [5, 10, 15, 20, 25, 50];

const THRESHOLD_OPTIONS: { label: string; value: number | null }[] = [
  { label: 'No minimum', value: null },
  { label: '≥ 0.3 (Low)', value: 0.3 },
  { label: '≥ 0.5 (Medium)', value: 0.5 },
  { label: '≥ 0.7 (High)', value: 0.7 },
  { label: '≥ 0.9 (Very High)', value: 0.9 },
];

export const SearchFilters: React.FC<SearchFiltersProps> = ({
  topK,
  onTopKChange,
  scoreThreshold,
  onScoreThresholdChange,
  disabled = false,
}) => {
  return (
    <div className="flex items-center gap-4 flex-wrap">
      <div className="flex items-center gap-2">
        <SlidersHorizontal className="h-4 w-4 text-slate-500" />
        <span className="text-xs font-medium text-slate-400">Filters:</span>
      </div>

      {/* Top K Selector */}
      <div className="flex items-center gap-1.5">
        <label htmlFor="search-topk" className="text-xs text-slate-500">
          Results:
        </label>
        <select
          id="search-topk"
          value={topK}
          onChange={(e) => onTopKChange(Number(e.target.value))}
          disabled={disabled}
          className="px-2.5 py-1.5 bg-slate-950/60 border border-slate-700/50 rounded-lg text-xs font-medium text-slate-300 focus-ring transition-all duration-200 disabled:opacity-50"
        >
          {TOP_K_OPTIONS.map((k) => (
            <option key={k} value={k}>
              Top {k}
            </option>
          ))}
        </select>
      </div>

      {/* Score Threshold Selector */}
      <div className="flex items-center gap-1.5">
        <label htmlFor="search-threshold" className="text-xs text-slate-500">
          Similarity:
        </label>
        <select
          id="search-threshold"
          value={scoreThreshold === null ? '' : String(scoreThreshold)}
          onChange={(e) => {
            const val = e.target.value;
            onScoreThresholdChange(val === '' ? null : Number(val));
          }}
          disabled={disabled}
          className="px-2.5 py-1.5 bg-slate-950/60 border border-slate-700/50 rounded-lg text-xs font-medium text-slate-300 focus-ring transition-all duration-200 disabled:opacity-50"
        >
          {THRESHOLD_OPTIONS.map((opt) => (
            <option key={opt.label} value={opt.value === null ? '' : String(opt.value)}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
};
