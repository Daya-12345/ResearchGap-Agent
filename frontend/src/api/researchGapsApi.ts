import { apiClient } from './client';
import type { ResearchGapRead, ResearchGapReportRead } from '../types';

export const researchGapsApi = {
  detectGaps: async (
    projectId: string,
    options?: { signal?: AbortSignal; operationId?: string }
  ): Promise<{ status: string; operation_id: string }> => {
    const query = options?.operationId ? `?operation_id=${encodeURIComponent(options.operationId)}` : '';
    const response = await apiClient.post<{ status: string; operation_id: string }>(
      `/projects/${projectId}/research-gaps/detect${query}`,
      undefined,
      {
        signal: options?.signal,
      }
    );
    return response.data;
  },

  getLatestReport: async (projectId: string): Promise<ResearchGapReportRead> => {
    const response = await apiClient.get<ResearchGapReportRead>(
      `/projects/${projectId}/research-gaps`
    );
    return response.data;
  },

  getGapById: async (projectId: string, gapId: string): Promise<ResearchGapRead> => {
    const response = await apiClient.get<ResearchGapRead>(
      `/projects/${projectId}/research-gaps/${gapId}`
    );
    return response.data;
  },
};
