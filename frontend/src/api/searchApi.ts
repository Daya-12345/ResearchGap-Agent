import { apiClient } from './client';
import type { SearchQueryRequest, SearchResponse } from '../types';

export const searchApi = {
  search: async (projectId: string, params: SearchQueryRequest): Promise<SearchResponse> => {
    const response = await apiClient.post<SearchResponse>(
      `/projects/${projectId}/search`,
      params
    );
    return response.data;
  },
};
