import React, { useState, useEffect } from 'react';
import { useParams, Link, useNavigate, useLocation } from 'react-router-dom';
import {
  FileText,
  Sparkles,
  Compass,
  Search,
  LayoutDashboard,
  ChevronRight,
  Edit2,
  Trash2,
} from 'lucide-react';
import { useProjectSummary } from '../hooks/useProjectSummary';
import { useProjectPapers } from '../hooks/useProjectPapers';
import { projectsApi } from '../api/projectsApi';
import type { PaperList, ProjectCreate, ProjectUpdate } from '../types';
import { PaperDropzone } from '../components/papers/PaperDropzone';
import { PaperTable } from '../components/papers/PaperTable';
import { PaperDetailModal } from '../components/papers/PaperDetailModal';
import { AnalysisWorkspaceView } from './AnalysisWorkspaceView';
import { ResearchGapsWorkspaceView } from './ResearchGapsWorkspaceView';
import { SemanticSearchWorkspaceView } from './SemanticSearchWorkspaceView';
import { ReportWorkspaceView } from './ReportWorkspaceView';
import { ProjectFormModal } from '../components/projects/ProjectFormModal';
import { ConfirmModal } from '../components/common/ConfirmModal';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { AlertBanner } from '../components/common/AlertBanner';
import { EmptyState } from '../components/common/EmptyState';

export const ProjectWorkspacePage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const navigate = useNavigate();
  const location = useLocation();

  const { summary, loading, error, refreshSummary } = useProjectSummary(projectId);
  const { papers, loading: papersLoading, refreshPapers, deletePaper } = useProjectPapers(projectId);

  // Edit / Delete Project Modal state
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [isDeleteProjectOpen, setIsDeleteProjectOpen] = useState(false);
  const [isDeletingProject, setIsDeletingProject] = useState(false);

  // View Paper Detail Modal state
  const [selectedPaperId, setSelectedPaperId] = useState<string | null>(null);

  // Delete Paper Confirmation Modal state
  const [deletingPaper, setDeletingPaper] = useState<PaperList | null>(null);
  const [isDeletingPaper, setIsDeletingPaper] = useState(false);

  // Determine active tab (unconditional for Rules of Hooks)
  const currentPath = location.pathname;
  const isTabActive = (suffix: string) => {
    if (!projectId) return false;
    if (suffix === '') return currentPath === `/projects/${projectId}` || currentPath === `/projects/${projectId}/`;
    return currentPath.includes(`/projects/${projectId}/${suffix}`);
  };

  // Redirect unknown subpaths back to project root
  const validSuffixes = ['', 'papers', 'analysis', 'gaps', 'search', 'report'];
  const hasMatchedTab = validSuffixes.some((s) => isTabActive(s));

  useEffect(() => {
    if (projectId && summary && !hasMatchedTab) {
      navigate(`/projects/${projectId}`, { replace: true });
    }
  }, [hasMatchedTab, projectId, summary, navigate]);

  if (loading && !summary) {
    return <LoadingSpinner message="Loading project workspace summary..." />;
  }

  if (error) {
    return (
      <AlertBanner
        type="error"
        title="Failed to Load Project Workspace"
        message={error}
        onRetry={refreshSummary}
      />
    );
  }

  if (!summary) {
    return (
      <AlertBanner
        type="warning"
        title="Project Not Found"
        message="The requested research project could not be found."
      />
    );
  }

  const { project, stats, latest_research_gap_report } = summary;

  // Project Edit & Delete Handlers
  const handleUpdateProject = async (data: ProjectCreate | ProjectUpdate) => {
    await projectsApi.update(project.id, data as ProjectUpdate);
    await refreshSummary();
  };

  const handleDeleteProject = async () => {
    try {
      setIsDeletingProject(true);
      await projectsApi.delete(project.id);
      navigate('/');
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : 'Failed to delete project');
    } finally {
      setIsDeletingProject(false);
    }
  };

  // Paper Handlers
  const handleConfirmDeletePaper = async () => {
    if (!deletingPaper) return;
    try {
      setIsDeletingPaper(true);
      await deletePaper(deletingPaper.id);
      await refreshSummary();
      setDeletingPaper(null);
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : 'Failed to delete paper');
    } finally {
      setIsDeletingPaper(false);
    }
  };

  const handleUploadSuccess = async () => {
    await refreshPapers();
    await refreshSummary();
  };

  const tabs = [
    { to: `/projects/${project.id}`, label: 'Overview', icon: LayoutDashboard, suffix: '', iconColor: '' },
    { to: `/projects/${project.id}/papers`, label: `Papers (${papers.length})`, icon: FileText, suffix: 'papers', iconColor: '' },
    { to: `/projects/${project.id}/analysis`, label: `Analysis (${stats.analyzed_papers})`, icon: Sparkles, suffix: 'analysis', iconColor: 'text-indigo-400' },
    { to: `/projects/${project.id}/gaps`, label: `Research Gaps (${stats.total_research_gaps_detected})`, icon: Compass, suffix: 'gaps', iconColor: 'text-amber-400' },
    { to: `/projects/${project.id}/search`, label: 'Semantic Search', icon: Search, suffix: 'search', iconColor: '' },
    { to: `/projects/${project.id}/report`, label: 'Report', icon: FileText, suffix: 'report', iconColor: 'text-emerald-400' },
  ];

  return (
    <div className="space-y-6 animate-fade-in-up">
      {/* Breadcrumbs */}
      <div className="flex items-center gap-2 text-xs text-slate-400">
        <Link to="/" className="hover:text-white transition-colors duration-200">
          Projects
        </Link>
        <ChevronRight className="h-3 w-3 text-slate-600" />
        <span className="text-white font-medium">{project.name}</span>
      </div>

      {/* Project Workspace Header */}
      <div className="glass-card rounded-xl p-6">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white tracking-tight font-heading">{project.name}</h1>
            {project.description && (
              <p className="text-sm text-slate-400 mt-2 max-w-3xl leading-relaxed">
                {project.description}
              </p>
            )}
          </div>
          <div className="flex items-center gap-2 flex-shrink-0">
            <button
              onClick={() => setIsEditModalOpen(true)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 glass-panel hover:bg-slate-700/50 text-slate-300 text-xs font-medium rounded-lg transition-all duration-200"
            >
              <Edit2 className="h-3.5 w-3.5" /> Edit
            </button>
            <button
              onClick={() => setIsDeleteProjectOpen(true)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 text-xs font-medium rounded-lg transition-all duration-200 border border-rose-500/20"
            >
              <Trash2 className="h-3.5 w-3.5" /> Delete
            </button>
          </div>
        </div>

        {/* Tab Sub-Navigation */}
        <div className="flex items-center gap-1 mt-6 pt-6 border-t border-slate-800/50 overflow-x-auto custom-scrollbar">
          {tabs.map((tab) => {
            const active = isTabActive(tab.suffix);
            return (
              <Link
                key={tab.to}
                to={tab.to}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 whitespace-nowrap ${
                  active
                    ? 'bg-indigo-600/15 text-white border border-indigo-500/25 shadow-[0_0_12px_rgba(99,102,241,0.08)]'
                    : 'text-slate-400 hover:text-white hover:bg-slate-800/50'
                }`}
              >
                <tab.icon className={`h-4 w-4 ${active ? tab.iconColor || 'text-indigo-400' : ''}`} />
                {tab.label}
              </Link>
            );
          })}
        </div>
      </div>

      {/* Sub-Routes Content with Keep-Alive to preserve active background processes across tab switches */}
      <div className={isTabActive('') ? 'space-y-6 animate-fade-in' : 'hidden'}>
        {/* Overview Tab */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[
            { label: 'Total Papers', value: papers.length, sub: 'Uploaded PDF documents', color: 'text-white', accent: 'from-slate-500 to-slate-600' },
            { label: 'Text Extracted', value: stats.completed_papers, sub: stats.failed_papers > 0 ? `${stats.failed_papers} failed` : 'Ready for search', color: 'text-emerald-400', accent: 'from-emerald-500 to-emerald-600' },
            { label: 'LLM Analyzed', value: stats.analyzed_papers, sub: 'Structured information extracted', color: 'text-indigo-400', accent: 'from-indigo-500 to-indigo-600' },
            { label: 'Gaps Identified', value: stats.total_research_gaps_detected, sub: 'Evidence-grounded synthesis', color: 'text-amber-400', accent: 'from-amber-500 to-amber-600' },
          ].map((stat, i) => (
            <div
              key={stat.label}
              className="glass-card rounded-xl p-5 hover-lift-sm transition-all duration-300 relative overflow-hidden group"
              style={{ animationDelay: `${i * 0.05}s` }}
            >
              {/* Top accent bar */}
              <div className={`absolute top-0 left-0 right-0 h-[2px] bg-gradient-to-r ${stat.accent} opacity-60 group-hover:opacity-100 transition-opacity`} />
              <div className="text-[10px] font-semibold uppercase tracking-widest text-slate-500">
                {stat.label}
              </div>
              <div className={`text-2xl font-bold ${stat.color} mt-2 font-heading`}>{stat.value}</div>
              <div className="text-xs text-slate-500 mt-1">{stat.sub}</div>
            </div>
          ))}
        </div>

        {/* Latest Research Gap Report */}
        {latest_research_gap_report && (
          <div className="glass-card rounded-xl p-6 space-y-4">
            <h3 className="font-heading font-semibold text-lg text-white flex items-center gap-2">
              <Compass className="h-5 w-5 text-amber-400" />
              Latest Research Gap Report
            </h3>
            {latest_research_gap_report.summary && (
              <p className="text-sm text-slate-300 glass-panel p-4 rounded-lg leading-relaxed">
                {latest_research_gap_report.summary}
              </p>
            )}
          </div>
        )}

        {/* Quick Upload Dropzone Section */}
        <div className="glass-card rounded-xl p-6 space-y-4">
          <h3 className="font-heading font-semibold text-lg text-white flex items-center gap-2">
            <FileText className="h-5 w-5 text-indigo-400" />
            Quick Paper Upload
          </h3>
          <PaperDropzone projectId={project.id} onUploadSuccess={handleUploadSuccess} />
        </div>

        {/* Papers Listing Preview */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-heading font-semibold text-lg text-white">Project Papers ({papers.length})</h3>
            {papers.length > 0 && (
              <Link
                to={`/projects/${project.id}/papers`}
                className="text-xs text-indigo-400 hover:text-indigo-300 font-medium transition-colors group/link inline-flex items-center gap-1"
              >
                Manage papers
                <span className="transition-transform duration-200 group-hover/link:translate-x-0.5">→</span>
              </Link>
            )}
          </div>
          {papers.length === 0 ? (
            <EmptyState
              icon={<FileText className="h-10 w-10 text-slate-500" />}
              title="No Papers Uploaded"
              description="Upload research paper PDFs to extract text, perform semantic search, and detect research gaps."
            />
          ) : (
            <PaperTable
              papers={papers}
              onViewDetails={(id) => setSelectedPaperId(id)}
              onDeletePaper={(p) => setDeletingPaper(p)}
            />
          )}
        </div>
      </div>

      {/* Papers Tab */}
      <div className={isTabActive('papers') ? 'space-y-6 animate-fade-in' : 'hidden'}>
        {/* Paper Upload Dropzone */}
        <div className="glass-card rounded-xl p-6 space-y-4">
          <h3 className="font-heading font-semibold text-lg text-white flex items-center gap-2">
            <FileText className="h-5 w-5 text-indigo-400" />
            Upload Research Papers (PDF)
          </h3>
          <PaperDropzone projectId={project.id} onUploadSuccess={handleUploadSuccess} />
        </div>

        {/* Paper Table / Management */}
        <div className="space-y-4">
          <h3 className="font-heading font-semibold text-lg text-white">
            Uploaded Papers ({papers.length})
          </h3>

          {papersLoading ? (
            <LoadingSpinner message="Loading paper list..." />
          ) : papers.length === 0 ? (
            <EmptyState
              icon={<FileText className="h-10 w-10 text-slate-500" />}
              title="No Uploaded Papers"
              description="Drag & drop PDF files above to start processing your literature corpus."
            />
          ) : (
            <PaperTable
              papers={papers}
              onViewDetails={(id) => setSelectedPaperId(id)}
              onDeletePaper={(p) => setDeletingPaper(p)}
            />
          )}
        </div>
      </div>

      {/* Structured Paper Analysis Tab */}
      <div className={isTabActive('analysis') ? 'space-y-6 animate-fade-in' : 'hidden'}>
        <AnalysisWorkspaceView
          projectId={project.id}
          papers={papers}
          onRefreshProject={refreshSummary}
        />
      </div>

      {/* Research Gaps Tab */}
      <div className={isTabActive('gaps') ? 'space-y-6 animate-fade-in' : 'hidden'}>
        <ResearchGapsWorkspaceView
          projectId={project.id}
          analyzedPapersCount={stats.analyzed_papers}
          onRefreshProject={refreshSummary}
        />
      </div>

      {/* Semantic Search Tab */}
      <div className={isTabActive('search') ? 'space-y-6 animate-fade-in' : 'hidden'}>
        <SemanticSearchWorkspaceView
          projectId={project.id}
          completedPapersCount={stats.completed_papers}
        />
      </div>

      {/* Report Tab */}
      <div className={isTabActive('report') ? 'space-y-6 animate-fade-in' : 'hidden'}>
        <ReportWorkspaceView
          projectId={project.id}
          completedPapersCount={stats.analyzed_papers}
        />
      </div>

      {/* Edit Project Modal */}
      <ProjectFormModal
        isOpen={isEditModalOpen}
        project={project}
        onClose={() => setIsEditModalOpen(false)}
        onSubmit={handleUpdateProject}
      />

      {/* Delete Project Modal */}
      <ConfirmModal
        isOpen={isDeleteProjectOpen}
        title="Delete Research Project"
        message={`Are you sure you want to delete "${project.name}"? All associated papers and extracted text will be permanently deleted.`}
        confirmLabel="Delete Project"
        isSubmitting={isDeletingProject}
        onConfirm={handleDeleteProject}
        onClose={() => setIsDeleteProjectOpen(false)}
      />

      {/* View Paper Details Modal */}
      <PaperDetailModal paperId={selectedPaperId} onClose={() => setSelectedPaperId(null)} />

      {/* Delete Paper Modal */}
      <ConfirmModal
        isOpen={Boolean(deletingPaper)}
        title="Delete Research Paper"
        message={`Are you sure you want to delete paper "${deletingPaper?.title}"?`}
        confirmLabel="Delete Paper"
        isSubmitting={isDeletingPaper}
        onConfirm={handleConfirmDeletePaper}
        onClose={() => setDeletingPaper(null)}
      />
    </div>
  );
};
