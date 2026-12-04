import { apiClient } from './client';
import type {
  ProjectCreate,
  ProjectRead,
  ProjectSummary,
  ProjectUpdate,
} from '../types';

export const projectsApi = {
  list: async (): Promise<ProjectRead[]> => {
    const response = await apiClient.get<ProjectRead[]>('/projects');
    return response.data;
  },

  get: async (id: string): Promise<ProjectRead> => {
    const response = await apiClient.get<ProjectRead>(`/projects/${id}`);
    return response.data;
  },

  getSummary: async (id: string): Promise<ProjectSummary> => {
    const response = await apiClient.get<ProjectSummary>(`/projects/${id}/summary`);
    return response.data;
  },

  create: async (data: ProjectCreate): Promise<ProjectRead> => {
    const response = await apiClient.post<ProjectRead>('/projects', data);
    return response.data;
  },

  update: async (id: string, data: ProjectUpdate): Promise<ProjectRead> => {
    const response = await apiClient.patch<ProjectRead>(`/projects/${id}`, data);
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await apiClient.delete(`/projects/${id}`);
  },
};
