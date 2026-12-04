import React, { useCallback } from 'react';
import { Search as SearchIcon, X, Loader2 } from 'lucide-react';

interface SearchInputProps {
  query: string;
  onQueryChange: (value: string) => void;
  onSearch: () => void;
  onClear: () => void;
  loading: boolean;
  hasResults: boolean;
}

export const SearchInput: React.FC<SearchInputProps> = ({
  query,
  onQueryChange,
  onSearch,
  onClear,
  loading,
  hasResults,
}) => {
  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent<HTMLInputElement>) => {
      if (e.key === 'Enter' && !loading) {
        onSearch();
      }
    },
    [onSearch, loading]
  );

  const showClear = query.trim().length > 0 || hasResults;

  return (
    <div className="flex items-center gap-3">
      <div className="relative flex-1">
        <SearchIcon className="absolute left-3.5 top-3 h-4.5 w-4.5 text-slate-500" />
        <input
          type="text"
          value={query}
          onChange={(e) => onQueryChange(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Search your research papers..."
          disabled={loading}
          className="w-full pl-10 pr-4 py-2.5 bg-slate-950/60 border border-slate-700/50 rounded-lg text-sm text-white placeholder-slate-500 focus-ring transition-all duration-200 disabled:opacity-50"
        />
      </div>

      <button
        onClick={onSearch}
        disabled={loading || !query.trim()}
        className="inline-flex items-center gap-2 px-5 py-2.5 gradient-btn text-white text-sm font-medium rounded-lg disabled:opacity-40 disabled:cursor-not-allowed disabled:transform-none disabled:shadow-none flex-shrink-0"
      >
        {loading ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>Searching...</span>
          </>
        ) : (
          <>
            <SearchIcon className="h-4 w-4" />
            <span>Search</span>
          </>
        )}
      </button>

      {showClear && (
        <button
          onClick={onClear}
          disabled={loading}
          className="inline-flex items-center gap-1.5 px-3 py-2.5 glass-panel hover:bg-slate-700/50 text-slate-300 text-sm font-medium rounded-lg transition-all duration-200 disabled:opacity-40 flex-shrink-0"
          title="Clear search"
        >
          <X className="h-4 w-4" />
          <span>Clear</span>
        </button>
      )}
    </div>
  );
};
