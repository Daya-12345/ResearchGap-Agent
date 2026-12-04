import { apiClient } from './client';

export interface OperationProgress {
  total: number;
  completed: number;
  current_index: number;
  current_paper_id?: string | null;
  current_paper_title?: string | null;
  current_status?: string | null;
}

export interface OperationRead {
  operation_id: string;
  type: string;
  status: 'PENDING' | 'RUNNING' | 'COMPLETED' | 'FAILED' | 'CANCELLED';
  progress?: OperationProgress | null;
  metadata: Record<string, unknown>;
  error_message?: string | null;
  duration_ms?: number | null;
  stage_timings?: Record<string, number>;
  created_at: string;
  updated_at: string;
}

export const operationsApi = {
  startOperation: async (
    type: string,
    metadata?: Record<string, unknown>
  ): Promise<OperationRead> => {
    const response = await apiClient.post<OperationRead>('/operations/start', {
      type,
      metadata: metadata || {},
    });
    return response.data;
  },

  cancelOperation: async (operationId: string): Promise<OperationRead> => {
    const response = await apiClient.post<OperationRead>(
      `/operations/${operationId}/cancel`
    );
    return response.data;
  },

  getOperationStatus: async (operationId: string): Promise<OperationRead> => {
    const response = await apiClient.get<OperationRead>(`/operations/${operationId}`);
    return response.data;
  },
};
