import { useCallback, useEffect, useRef, useState } from 'react';
import { papersApi } from '../api/papersApi';
import type { PaperList } from '../types';

export function useProjectPapers(projectId: string | undefined) {
  const [papers, setPapers] = useState<PaperList[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const timerRef = useRef<number | null>(null);

  const fetchPapers = useCallback(async () => {
    if (!projectId) return [];
    try {
      setError(null);
      const data = await papersApi.list(projectId);
      setPapers(data);
      return data;
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to load project papers';
      setError(msg);
      throw err;
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  // Check if any paper is in PENDING or PROCESSING status
  const hasProcessingPapers = papers.some(
    (p) => p.processing_status === 'PENDING' || p.processing_status === 'PROCESSING'
  );

  // Polling setup: if there are processing papers, poll every 2.5 seconds
  useEffect(() => {
    if (!projectId) return;

    fetchPapers().catch(() => {});

    return () => {
      if (timerRef.current !== null) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
    };
  }, [projectId, fetchPapers]);

  useEffect(() => {
    if (hasProcessingPapers) {
      if (timerRef.current === null) {
        timerRef.current = window.setInterval(() => {
          fetchPapers().catch(() => {});
        }, 2500);
      }
    } else {
      if (timerRef.current !== null) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
    }

    return () => {
      if (timerRef.current !== null) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
    };
  }, [hasProcessingPapers, fetchPapers]);

  const deletePaper = async (paperId: string) => {
    await papersApi.delete(paperId);
    await fetchPapers();
  };

  return {
    papers,
    loading,
    error,
    refreshPapers: fetchPapers,
    deletePaper,
    hasProcessingPapers,
  };
}
