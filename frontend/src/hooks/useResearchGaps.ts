import { useCallback, useRef, useState, useEffect } from 'react';
import { researchGapsApi } from '../api/researchGapsApi';
import { operationsApi } from '../api/operationsApi';
import { ApiError } from '../api/client';
import type { ResearchGapReportRead } from '../types';

export function useResearchGaps(projectId: string | undefined) {
  const [report, setReport] = useState<ResearchGapReportRead | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [isDetecting, setIsDetecting] = useState<boolean>(false);
  const [lastOperation, setLastOperation] = useState<import('../api/operationsApi').OperationRead | null>(null);

  const abortControllerRef = useRef<AbortController | null>(null);
  const activeOperationIdRef = useRef<string | null>(null);

  // Load the latest completed research gap report
  const loadReport = useCallback(async () => {
    if (!projectId) {
      setLoading(false);
      return;
    }

    try {
      setError(null);
      const data = await researchGapsApi.getLatestReport(projectId);
      setReport(data);
    } catch (err: unknown) {
      const status =
        err instanceof ApiError
          ? err.status
          : (err as { status?: number })?.status;

      if (status === 404) {
        setReport(null);
      } else {
        const msg = err instanceof Error ? err.message : 'Failed to load research gap report';
        setError(msg);
      }
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  const cancelDetection = useCallback(async () => {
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
    setIsDetecting(false);
    setError(null);
    if (projectId) sessionStorage.removeItem(`gap_detection_${projectId}`);
    try {
      if (projectId) {
        const data = await researchGapsApi.getLatestReport(projectId);
        setReport(data);
      }
    } catch {
      // 404 or fetch error on cancel is harmless
    }
  }, [projectId]);

  const pollOperation = useCallback(async (opId: string) => {
    let currentOp: import('../api/operationsApi').OperationRead | null = null;
    let failCount = 0;
    while (true) {
      if (abortControllerRef.current?.signal.aborted) {
        throw new ApiError('Request was cancelled by user.', 0, 'Cancelled');
      }
      await new Promise((resolve) => setTimeout(resolve, 3000));
      try {
        currentOp = await operationsApi.getOperationStatus(opId);
        setLastOperation(currentOp);
        failCount = 0;
        if (currentOp.status !== 'PENDING' && currentOp.status !== 'RUNNING') {
          break;
        }
      } catch (e: any) {
        console.warn('Failed to fetch operation status', e);
        failCount++;
        if (e.status === 404 || failCount > 3) {
          throw new Error('Lost connection to background operation (server may have restarted).');
        }
      }
    }
    return currentOp;
  }, []);

  // Re-hydrate polling if there's a running operation in sessionStorage
  useEffect(() => {
    if (!projectId) return;
    const savedOpId = sessionStorage.getItem(`gap_detection_${projectId}`);
    if (savedOpId && !isDetecting) {
      setIsDetecting(true);
      activeOperationIdRef.current = savedOpId;
      abortControllerRef.current = new AbortController();

      pollOperation(savedOpId)
        .then(async (currentOp) => {
          if (currentOp.status === 'FAILED') {
            throw new Error(currentOp.error_message || 'Failed to detect research gaps');
          } else if (currentOp.status === 'COMPLETED') {
            const data = await researchGapsApi.getLatestReport(projectId);
            setReport(data);
          }
        })
        .catch((err) => {
          if ((err as ApiError)?.detail !== 'Cancelled' && (err as Error)?.name !== 'CanceledError') {
            setError(err instanceof Error ? err.message : 'Failed to detect research gaps');
          }
        })
        .finally(() => {
          setIsDetecting(false);
          activeOperationIdRef.current = null;
          abortControllerRef.current = null;
          sessionStorage.removeItem(`gap_detection_${projectId}`);
        });
    }
  }, [projectId, isDetecting, pollOperation]);

  // Trigger research gap detection
  const detectGaps = useCallback(async (): Promise<ResearchGapReportRead | null> => {
    if (!projectId) return null;

    try {
      const op = await operationsApi.startOperation('research_gap_detection', { projectId });
      activeOperationIdRef.current = op.operation_id;
      abortControllerRef.current = new AbortController();
      setIsDetecting(true);
      setError(null);
      sessionStorage.setItem(`gap_detection_${projectId}`, op.operation_id);

      await researchGapsApi.detectGaps(projectId, {
        signal: abortControllerRef.current.signal,
        operationId: op.operation_id,
      });

      const currentOp = await pollOperation(op.operation_id);

      if (currentOp.status === 'FAILED') {
        throw new Error(currentOp.error_message || 'Failed to detect research gaps');
      }

      if (currentOp.status === 'CANCELLED') {
        throw new ApiError('Request was cancelled by user.', 0, 'Cancelled');
      }

      const data = await researchGapsApi.getLatestReport(projectId);
      setReport(data);
      setError(null);
      return data;
    } catch (err: unknown) {
      if ((err as ApiError)?.detail === 'Cancelled' || (err as Error)?.name === 'CanceledError') {
        return null;
      }

      const msg =
        err instanceof ApiError
          ? err.detail || err.message
          : err instanceof Error
          ? err.message
          : 'Failed to detect research gaps';
      setError(msg);

      if (!report) {
        try {
          const latest = await researchGapsApi.getLatestReport(projectId);
          setReport(latest);
        } catch {}
      }
      return null;
    } finally {
      setIsDetecting(false);
      activeOperationIdRef.current = null;
      abortControllerRef.current = null;
      if (projectId) sessionStorage.removeItem(`gap_detection_${projectId}`);
    }
  }, [projectId, report, pollOperation]);

  return {
    report,
    loading,
    error,
    isDetecting,
    lastOperation,
    loadReport,
    detectGaps,
    cancelDetection,
  };
}
