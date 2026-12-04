import { useCallback } from 'react';
import { projectsApi } from '../api/projectsApi';
import type { ProjectCreate, ProjectRead } from '../types';
import { useAsync } from './useAsync';

export function useProjects() {
  const fetchProjects = useCallback(() => projectsApi.list(), []);
  const { data: projects, loading, error, execute: refreshProjects } = useAsync<ProjectRead[]>(fetchProjects);

  const createProject = async (payload: ProjectCreate): Promise<ProjectRead> => {
    const newProject = await projectsApi.create(payload);
    await refreshProjects();
    return newProject;
  };

  const deleteProject = async (id: string): Promise<void> => {
    await projectsApi.delete(id);
    await refreshProjects();
  };

  return {
    projects: projects || [],
    loading,
    error,
    refreshProjects,
    createProject,
    deleteProject,
  };
}
