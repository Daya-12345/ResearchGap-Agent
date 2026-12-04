import { apiClient } from './client';
import type { PaperAnalysisRead } from '../types';

export const analysisApi = {
  analyzePaper: async (
    paperId: string,
    options?: { signal?: AbortSignal; operationId?: string }
  ): Promise<PaperAnalysisRead> => {
    const query = options?.operationId ? `?operation_id=${encodeURIComponent(options.operationId)}` : '';
    const response = await apiClient.post<PaperAnalysisRead>(
      `/papers/${paperId}/analyze${query}`,
      undefined,
      options
    );
    return response.data;
  },

  getPaperAnalysis: async (
    paperId: string,
    options?: { signal?: AbortSignal }
  ): Promise<PaperAnalysisRead> => {
    const response = await apiClient.get<PaperAnalysisRead>(
      `/papers/${paperId}/analysis`,
      options
    );
    return response.data;
  },

  analyzeAllProjectPapers: async (
    projectId: string,
    options?: { signal?: AbortSignal; operationId?: string }
  ): Promise<{ status: string; operation_id: string }> => {
    const query = options?.operationId ? `?operation_id=${encodeURIComponent(options.operationId)}` : '';
    const response = await apiClient.post<{ status: string; operation_id: string }>(
      `/projects/${projectId}/analyze-all${query}`,
      undefined,
      options
    );
    return response.data;
  },
};
