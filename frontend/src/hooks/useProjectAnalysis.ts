import { useCallback, useEffect, useRef, useState } from 'react';
import { analysisApi } from '../api/analysisApi';
import { operationsApi, type OperationProgress } from '../api/operationsApi';
import { ApiError } from '../api/client';
import type { PaperAnalysisRead, PaperList } from '../types';

export function useProjectAnalysis(projectId: string | undefined, papers: PaperList[]) {
  const [analysesMap, setAnalysesMap] = useState<Record<string, PaperAnalysisRead | null>>({});
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // ID of single paper currently being analyzed
  const [analyzingPaperId, setAnalyzingPaperId] = useState<string | null>(null);

  // Batch analysis loading state (synchronous request handling)
  const [isBatchAnalyzing, setIsBatchAnalyzing] = useState<boolean>(false);

  // Live progress tracked from GET /operations/{id}
  const [batchProgress, setBatchProgress] = useState<OperationProgress | null>(null);
  
  const [lastBatchOperation, setLastBatchOperation] = useState<import('../api/operationsApi').OperationRead | null>(null);

  const timerRef = useRef<number | null>(null);
  const progressPollRef = useRef<number | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);
  const activeOperationIdRef = useRef<string | null>(null);

  const stopProgressPolling = useCallback(() => {
    if (progressPollRef.current !== null) {
      clearInterval(progressPollRef.current);
      progressPollRef.current = null;
    }
  }, []);

  // Load existing analysis records for all project papers
  const loadAnalyses = useCallback(async () => {
    if (!papers || papers.length === 0) {
      setAnalysesMap({});
      setLoading(false);
      return;
    }

    try {
      setError(null);

      // Fetch analyses in parallel, treating 404 as un-analyzed (null)
      const results = await Promise.all(
        papers.map(async (paper) => {
          try {
            const analysis = await analysisApi.getPaperAnalysis(paper.id);
            return { paperId: paper.id, analysis };
          } catch (err: unknown) {
            const status =
              err instanceof ApiError
                ? err.status
                : (err as { status?: number })?.status;

            if (status === 404) {
              return { paperId: paper.id, analysis: null };
            }
            // Rethrow genuine errors (500, network error, etc.) so loadAnalyses surfaces the error
            throw err;
          }
        })
      );

      const newMap: Record<string, PaperAnalysisRead | null> = {};
      results.forEach(({ paperId, analysis }) => {
        newMap[paperId] = analysis;
      });

      setAnalysesMap(newMap);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to load paper analyses';
      setError(msg);
    } finally {
      setLoading(false);
    }
  }, [papers]);

  // Initial load
  useEffect(() => {
    loadAnalyses().catch(() => {});
  }, [loadAnalyses]);

  // Check if any paper analysis is in PENDING or PROCESSING status
  const hasProcessingAnalyses = Object.values(analysesMap).some(
    (a) => a !== null && (a.analysis_status === 'PENDING' || a.analysis_status === 'PROCESSING')
  );

  // Background polling: if any analysis is processing in DB, poll every 2.5s
  useEffect(() => {
    if (hasProcessingAnalyses) {
      if (timerRef.current === null) {
        timerRef.current = window.setInterval(() => {
          loadAnalyses().catch(() => {});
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
  }, [hasProcessingAnalyses, loadAnalyses]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      stopProgressPolling();
      if (timerRef.current !== null) {
        clearInterval(timerRef.current);
        timerRef.current = null;
      }
    };
  }, [stopProgressPolling]);

  // Re-hydrate running operation if page was refreshed
  useEffect(() => {
    if (!projectId) return;
    const raw = sessionStorage.getItem(`analysis_op_${projectId}`);
    if (!raw) return;

    try {
      const saved = JSON.parse(raw);
      if (!saved.opId) return;

      const opId = saved.opId;
      activeOperationIdRef.current = opId;
      if (saved.type === 'batch') {
        setIsBatchAnalyzing(true);
      } else if (saved.paperId) {
        setAnalyzingPaperId(saved.paperId);
      }

      operationsApi.getOperationStatus(opId).then((currentOp) => {
        if (['COMPLETED', 'FAILED', 'CANCELLED'].includes(currentOp.status)) {
          sessionStorage.removeItem(`analysis_op_${projectId}`);
          setIsBatchAnalyzing(false);
          setAnalyzingPaperId(null);
          setBatchProgress(null);
          activeOperationIdRef.current = null;
          loadAnalyses().catch(() => {});
          return;
        }

        if (currentOp.progress) {
          setBatchProgress(currentOp.progress);
          if (currentOp.progress.current_paper_id) {
            setAnalyzingPaperId(currentOp.progress.current_paper_id);
          }
        }

        if (progressPollRef.current === null) {
          progressPollRef.current = window.setInterval(async () => {
            if (activeOperationIdRef.current !== opId) {
              stopProgressPolling();
              return;
            }
            try {
              const status = await operationsApi.getOperationStatus(opId);
              if (status.progress) {
                setBatchProgress(status.progress);
                if (status.progress.current_paper_id) {
                  setAnalyzingPaperId(status.progress.current_paper_id);
                }
              }
              if (['COMPLETED', 'FAILED', 'CANCELLED'].includes(status.status)) {
                stopProgressPolling();
                setIsBatchAnalyzing(false);
                setAnalyzingPaperId(null);
                setBatchProgress(null);
                activeOperationIdRef.current = null;
                sessionStorage.removeItem(`analysis_op_${projectId}`);
                loadAnalyses().catch(() => {});
              }
            } catch {
              // ignore transient network errors
            }
          }, 1000);
        }
      }).catch(() => {
        sessionStorage.removeItem(`analysis_op_${projectId}`);
      });
    } catch {
      sessionStorage.removeItem(`analysis_op_${projectId}`);
    }
  }, [projectId, loadAnalyses, stopProgressPolling]);

  const cancelAnalysis = useCallback(async () => {
    stopProgressPolling();
    const opId = activeOperationIdRef.current;
    if (opId) {
      try {
        await operationsApi.cancelOperation(opId);
      } catch (err) {
        console.warn('Cancellation endpoint error:', err);
      }
    }

    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
      abortControllerRef.current = null;
    }
    activeOperationIdRef.current = null;
    setAnalyzingPaperId(null);
    setIsBatchAnalyzing(false);
    setBatchProgress(null);
    if (projectId) {
      sessionStorage.removeItem(`analysis_op_${projectId}`);
    }
    await loadAnalyses();
  }, [projectId, loadAnalyses, stopProgressPolling]);

  // Trigger single paper analysis
  const analyzeSinglePaper = async (paperId: string): Promise<PaperAnalysisRead | null> => {
    stopProgressPolling();
    try {
      const op = await operationsApi.startOperation('single_paper_analysis', { paperId });
      const opId = op.operation_id;
      activeOperationIdRef.current = opId;
      abortControllerRef.current = new AbortController();
      setAnalyzingPaperId(paperId);
      setError(null);
      if (projectId) {
        sessionStorage.setItem(`analysis_op_${projectId}`, JSON.stringify({
          opId,
          type: 'single',
          paperId,
        }));
      }

      const paperObj = papers.find((p) => p.id === paperId);
      setBatchProgress({
        total: 1,
        completed: 0,
        current_index: 1,
        current_paper_id: paperId,
        current_paper_title: paperObj?.title || 'Paper',
        current_status: 'PROCESSING',
      });

      // Poll progress every 1s
      progressPollRef.current = window.setInterval(async () => {
        if (activeOperationIdRef.current !== opId) {
          stopProgressPolling();
          return;
        }
        try {
          const opStatus = await operationsApi.getOperationStatus(opId);
          if (activeOperationIdRef.current !== opId) return;

          if (opStatus.progress) {
            setBatchProgress(opStatus.progress);
          }

          if (['COMPLETED', 'FAILED', 'CANCELLED'].includes(opStatus.status)) {
            stopProgressPolling();
          }
        } catch {
          // Non-fatal transient polling error
        }
      }, 1000);

      const result = await analysisApi.analyzePaper(paperId, {
        signal: abortControllerRef.current.signal,
        operationId: opId,
      });
      setAnalysesMap((prev) => ({ ...prev, [paperId]: result }));
      return result;
    } catch (err: unknown) {
      if ((err as ApiError)?.detail === 'Cancelled' || (err as Error)?.name === 'CanceledError') {
        return null;
      }
      const msg = err instanceof Error ? err.message : 'Failed to analyze paper';
      setError(msg);
      throw err;
    } finally {
      stopProgressPolling();
      setAnalyzingPaperId(null);
      setBatchProgress(null);
      activeOperationIdRef.current = null;
      abortControllerRef.current = null;
      if (projectId) {
        sessionStorage.removeItem(`analysis_op_${projectId}`);
      }
    }
  };

  // Trigger batch analysis for all project papers
  const analyzeAllPapers = async (): Promise<void> => {
    if (!projectId) return;

    stopProgressPolling();

    try {
      const op = await operationsApi.startOperation('batch_paper_analysis', { projectId });
      const opId = op.operation_id;
      activeOperationIdRef.current = opId;
      abortControllerRef.current = new AbortController();
      setIsBatchAnalyzing(true);
      setError(null);
      sessionStorage.setItem(`analysis_op_${projectId}`, JSON.stringify({
        opId,
        type: 'batch',
      }));

      // Optimistic initial progress
      const candidates = papers.filter((p) => p.processing_status === 'COMPLETED');
      setBatchProgress({
        total: candidates.length,
        completed: 0,
        current_index: candidates.length > 0 ? 1 : 0,
        current_paper_id: candidates[0]?.id || null,
        current_paper_title: candidates[0]?.title || null,
        current_status: 'PROCESSING',
      });
      if (candidates[0]) {
        setAnalyzingPaperId(candidates[0].id);
      }

      await analysisApi.analyzeAllProjectPapers(projectId, {
        signal: abortControllerRef.current.signal,
        operationId: opId,
      });

      let currentOp = op;
      let lastCompletedCount = 0;

      // Poll until operation is complete or cancelled
      while (currentOp.status === 'PENDING' || currentOp.status === 'RUNNING') {
        if (abortControllerRef.current?.signal.aborted) {
          throw new ApiError('Request was cancelled by user.', 0, 'Cancelled');
        }
        await new Promise((resolve) => setTimeout(resolve, 1500));
        try {
          currentOp = await operationsApi.getOperationStatus(opId);
          if (activeOperationIdRef.current !== opId) return;

          if (currentOp.progress) {
            setBatchProgress(currentOp.progress);
            if (currentOp.progress.current_paper_id) {
              setAnalyzingPaperId(currentOp.progress.current_paper_id);
            }
            if (currentOp.progress.completed > lastCompletedCount) {
              lastCompletedCount = currentOp.progress.completed;
              // Refresh map so UI shows newly completed papers incrementally
              loadAnalyses().catch(() => {});
            }
          }
        } catch (e) {
          console.warn('Failed to fetch operation status', e);
        }
      }

      if (currentOp.status === 'FAILED') {
        throw new Error(currentOp.error_message || 'Failed to analyze project papers');
      }

      if (currentOp.status === 'CANCELLED') {
        throw new ApiError('Request was cancelled by user.', 0, 'Cancelled');
      }

      setLastBatchOperation(currentOp);
      await loadAnalyses();
    } catch (err: unknown) {
      if ((err as ApiError)?.detail === 'Cancelled' || (err as Error)?.name === 'CanceledError') {
        return;
      }
      const msg = err instanceof Error ? err.message : 'Failed to run batch paper analysis';
      setError(msg);
      throw err;
    } finally {
      setIsBatchAnalyzing(false);
      setBatchProgress(null);
      setAnalyzingPaperId(null);
      activeOperationIdRef.current = null;
      abortControllerRef.current = null;
      if (projectId) {
        sessionStorage.removeItem(`analysis_op_${projectId}`);
      }
    }
  };

  return {
    analysesMap,
    loading,
    error,
    refreshAnalyses: loadAnalyses,
    analyzeSinglePaper,
    analyzeAllPapers,
    cancelAnalysis,
    analyzingPaperId,
    isBatchAnalyzing,
    batchProgress,
    lastBatchOperation,
  };
}
