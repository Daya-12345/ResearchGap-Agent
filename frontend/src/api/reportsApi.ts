import { apiClient } from './client';
import type { ProjectReport } from '../types';

export const reportsApi = {
  list: async (projectId: string): Promise<ProjectReport[]> => {
    const response = await apiClient.get(`/projects/${projectId}/reports`);
    return response.data;
  },

  get: async (projectId: string, reportId: string): Promise<ProjectReport> => {
    const response = await apiClient.get(`/projects/${projectId}/reports/${reportId}`);
    return response.data;
  },

  generate: async (projectId: string): Promise<ProjectReport> => {
    const response = await apiClient.post(`/projects/${projectId}/reports`);
    return response.data;
  },

  download: async (projectId: string, reportId: string, format: 'pdf' | 'md' = 'pdf', filename: string) => {
    const response = await apiClient.get(`/projects/${projectId}/reports/${reportId}/download?format=${format}`, {
      responseType: 'blob'
    });
    
    const blob = new Blob([response.data], { 
      type: format === 'pdf' ? 'application/pdf' : 'text/markdown' 
    });
    
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.URL.revokeObjectURL(url);
  }
};
