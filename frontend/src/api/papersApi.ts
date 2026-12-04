import { apiClient } from './client';
import type { PaperList, PaperRead } from '../types';

export const papersApi = {
  upload: async (projectId: string, file: File): Promise<PaperRead> => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await apiClient.post<PaperRead>(
      `/projects/${projectId}/papers`,
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    );
    return response.data;
  },

  list: async (projectId: string): Promise<PaperList[]> => {
    const response = await apiClient.get<PaperList[]>(`/projects/${projectId}/papers`);
    return response.data;
  },

  get: async (paperId: string): Promise<PaperRead> => {
    const response = await apiClient.get<PaperRead>(`/papers/${paperId}`);
    return response.data;
  },

  delete: async (paperId: string): Promise<void> => {
    await apiClient.delete(`/papers/${paperId}`);
  },
};
