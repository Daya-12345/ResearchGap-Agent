import { useCallback, useState } from 'react';
import { searchApi } from '../api/searchApi';
import { ApiError } from '../api/client';
import type { SearchResultItem } from '../types';

export function useSemanticSearch(projectId: string | undefined) {
  const [query, setQuery] = useState<string>('');
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [totalResults, setTotalResults] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [hasSearched, setHasSearched] = useState<boolean>(false);

  // Filter settings — preserved across clear/reset
  const [topK, setTopK] = useState<number>(5);
  const [scoreThreshold, setScoreThreshold] = useState<number | null>(null);

  const executeSearch = useCallback(
    async (searchQuery: string) => {
      if (!projectId) return;

      const trimmed = searchQuery.trim();
      if (!trimmed) {
        setError('Please enter a search query.');
        return;
      }

      // Defensively clamp top_k to backend-supported range
      const safeTopK = Math.max(1, Math.min(100, topK));

      try {
        setLoading(true);
        setError(null);

        const response = await searchApi.search(projectId, {
          query: trimmed,
          top_k: safeTopK,
          score_threshold: scoreThreshold ?? undefined,
        });

        setResults(response.results);
        setTotalResults(response.total_results);
        setHasSearched(true);
      } catch (err: unknown) {
        const msg =
          err instanceof ApiError
            ? err.detail || err.message
            : err instanceof Error
            ? err.message
            : 'An error occurred while searching.';
        setError(msg);
        setResults([]);
        setTotalResults(0);
        setHasSearched(true);
      } finally {
        setLoading(false);
      }
    },
    [projectId, topK, scoreThreshold]
  );

  // Clear results and query but preserve filter preferences (top_k, score_threshold)
  const clearSearch = useCallback(() => {
    setQuery('');
    setResults([]);
    setTotalResults(0);
    setError(null);
    setHasSearched(false);
  }, []);

  return {
    query,
    setQuery,
    results,
    totalResults,
    loading,
    error,
    hasSearched,
    topK,
    setTopK,
    scoreThreshold,
    setScoreThreshold,
    executeSearch,
    clearSearch,
  };
}
