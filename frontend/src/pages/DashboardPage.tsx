import React, { useState } from 'react';
import { Plus, FolderKanban, Activity } from 'lucide-react';
import { useProjects } from '../hooks/useProjects';
import { projectsApi } from '../api/projectsApi';
import type { ProjectCreate, ProjectRead, ProjectUpdate } from '../types';
import { ProjectCard } from '../components/projects/ProjectCard';
import { ProjectFormModal } from '../components/projects/ProjectFormModal';
import { ConfirmModal } from '../components/common/ConfirmModal';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { AlertBanner } from '../components/common/AlertBanner';
import { EmptyState } from '../components/common/EmptyState';

export const DashboardPage: React.FC = () => {
  const { projects, loading, error, refreshProjects, createProject, deleteProject } = useProjects();

  // Form modal state (for Create & Edit)
  const [formModalOpen, setFormModalOpen] = useState(false);
  const [editingProject, setEditingProject] = useState<ProjectRead | null>(null);

  // Confirm delete modal state
  const [deletingProject, setDeletingProject] = useState<ProjectRead | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  const handleOpenCreate = () => {
    setEditingProject(null);
    setFormModalOpen(true);
  };

  const handleOpenEdit = (project: ProjectRead) => {
    setEditingProject(project);
    setFormModalOpen(true);
  };

  const handleSaveProject = async (data: ProjectCreate | ProjectUpdate) => {
    if (editingProject) {
      await projectsApi.update(editingProject.id, data as ProjectUpdate);
      await refreshProjects();
    } else {
      await createProject(data as ProjectCreate);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deletingProject) return;
    try {
      setIsDeleting(true);
      await deleteProject(deletingProject.id);
      setDeletingProject(null);
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : 'Failed to delete project');
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div className="space-y-8 animate-fade-in-up">
      {/* Header & Quick Action */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-3xl font-bold tracking-tight font-heading text-white">Recent Projects</h1>
          <p className="text-sm text-slate-400 mt-2">
            Manage literature synthesis projects, upload research papers, and detect research gaps.
          </p>
        </div>
        <button
          onClick={handleOpenCreate}
          className="inline-flex items-center gap-2 px-6 py-2.5 bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-medium rounded-lg transition-all shadow-[0_0_15px_rgba(16,185,129,0.3)] hover:shadow-[0_0_25px_rgba(16,185,129,0.5)] self-start sm:self-auto"
        >
          <Plus className="h-4 w-4" />
          Create Project
        </button>
      </div>

      {/* Error state */}
      {error && <AlertBanner type="error" title="Failed to load projects" message={error} onRetry={refreshProjects} />}

      {/* Loading state */}
      {loading ? (
        <LoadingSpinner message="Fetching research projects..." />
      ) : projects.length === 0 ? (
        <EmptyState
          icon={<FolderKanban className="h-12 w-12 text-slate-500" />}
          title="No Research Projects"
          description="Get started by creating your first research project to organize papers and analyze literature gaps."
          actionLabel="Create Project"
          onAction={handleOpenCreate}
        />
      ) : (
        <>
          {/* Quick Stats */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
            <div className="glass-card rounded-xl p-5 flex items-center justify-between">
              <div>
                <p className="text-sm text-slate-400 mb-1">Total Projects</p>
                <p className="text-2xl font-bold text-white">{projects.length}</p>
              </div>
              <div className="p-3 bg-emerald-500/10 rounded-lg text-emerald-400">
                <FolderKanban className="w-6 h-6" />
              </div>
            </div>
            <div className="glass-card rounded-xl p-5 flex items-center justify-between">
              <div>
                <p className="text-sm text-slate-400 mb-1">Active Projects</p>
                <p className="text-2xl font-bold text-white">{projects.length}</p>
              </div>
              <div className="p-3 bg-teal-500/10 rounded-lg text-teal-400">
                <Activity className="w-6 h-6" />
              </div>
            </div>
            <div className="glass-card rounded-xl p-5 flex items-center justify-between">
              <div>
                <p className="text-sm text-slate-400 mb-1">System Status</p>
                <div className="flex items-center gap-2 mt-1">
                  <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse"></span>
                  <span className="text-sm font-medium text-emerald-400">Online</span>
                </div>
              </div>
            </div>
          </div>

          {/* Project List */}
          <div className="flex flex-col gap-4">
            {projects.map((project, index) => (
              <div key={project.id} style={{ animationDelay: `${index * 0.06}s` }} className="animate-fade-in-up">
                <ProjectCard
                  project={project}
                  onEdit={handleOpenEdit}
                  onDelete={(p) => setDeletingProject(p)}
                />
              </div>
            ))}
          </div>
        </>
      )}

      {/* Create / Edit Project Modal */}
      <ProjectFormModal
        isOpen={formModalOpen}
        project={editingProject}
        onClose={() => setFormModalOpen(false)}
        onSubmit={handleSaveProject}
      />

      {/* Delete Confirmation Modal */}
      <ConfirmModal
        isOpen={Boolean(deletingProject)}
        title="Delete Research Project"
        message={`Are you sure you want to delete "${deletingProject?.name}"? All uploaded papers and vector store data for this project will be permanently removed.`}
        confirmLabel="Delete Project"
        isSubmitting={isDeleting}
        onConfirm={handleConfirmDelete}
        onClose={() => setDeletingProject(null)}
      />
    </div>
  );
};
