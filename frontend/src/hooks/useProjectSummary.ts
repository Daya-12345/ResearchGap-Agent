import { useCallback } from 'react';
import { projectsApi } from '../api/projectsApi';
import type { ProjectSummary } from '../types';
import { useAsync } from './useAsync';

export function useProjectSummary(projectId: string | undefined) {
  const fetchSummary = useCallback(() => {
    if (!projectId) return Promise.reject(new Error('Project ID is required'));
    return projectsApi.getSummary(projectId);
  }, [projectId]);

  const { data: summary, loading, error, execute: refreshSummary } = useAsync<ProjectSummary>(
    fetchSummary,
    { immediate: Boolean(projectId) }
  );

  return {
    summary,
    loading,
    error,
    refreshSummary,
  };
}
