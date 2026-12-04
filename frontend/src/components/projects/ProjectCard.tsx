import React from 'react';
import { Link } from 'react-router-dom';
import { Edit2, Trash2, ArrowRight, Activity, Calendar } from 'lucide-react';
import type { ProjectRead } from '../../types';
import { formatDate } from '../../utils/date';

interface ProjectCardProps {
  project: ProjectRead;
  onEdit: (project: ProjectRead) => void;
  onDelete: (project: ProjectRead) => void;
}

export const ProjectCard: React.FC<ProjectCardProps> = ({ project, onEdit, onDelete }) => {
  return (
    <div className="glass-card rounded-xl p-5 flex flex-col md:flex-row items-start md:items-center justify-between hover:border-emerald-500/30 hover:shadow-[0_8px_32px_rgba(0,0,0,0.5)] transition-all duration-300 group animate-fade-in-up relative overflow-hidden gap-6">
      {/* Left accent line */}
      <div className="absolute left-0 top-0 bottom-0 w-[3px] bg-gradient-to-b from-emerald-500/20 via-emerald-400 to-emerald-500/20 opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
      
      {/* Main Info */}
      <div className="flex-1 min-w-0 flex flex-col">
        <div className="flex flex-wrap items-center gap-3 mb-2">
          <h3 className="font-heading font-semibold text-lg text-slate-100 group-hover:text-white transition-colors duration-200 truncate">
            {project.name}
          </h3>
          <span className="px-2 py-0.5 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-[10px] font-medium tracking-wider uppercase">
            Active
          </span>
        </div>
        
        <p className="text-sm text-slate-400 line-clamp-1 mb-3">
          {project.description || 'No description provided for this research project.'}
        </p>
        
        <div className="flex items-center gap-4 text-xs text-slate-500">
          <div className="flex items-center gap-1.5">
            <Calendar className="h-3.5 w-3.5" />
            <span>Updated {formatDate(project.created_at)}</span>
          </div>
          <div className="flex items-center gap-1.5">
            <Activity className="h-3.5 w-3.5 text-emerald-500/70" />
            <span>Analysis ready</span>
          </div>
        </div>
      </div>

      {/* Actions */}
      <div className="flex items-center gap-4 mt-4 md:mt-0 w-full md:w-auto shrink-0 justify-between md:justify-end">
        <div className="flex items-center gap-1 opacity-100 md:opacity-0 md:group-hover:opacity-100 transition-opacity duration-200">
          <button
            onClick={(e) => { e.preventDefault(); onEdit(project); }}
            className="p-2 text-slate-400 hover:text-emerald-400 hover:bg-slate-800/80 rounded-lg transition-all duration-200"
            title="Edit Project"
          >
            <Edit2 className="h-4 w-4" />
          </button>
          <button
            onClick={(e) => { e.preventDefault(); onDelete(project); }}
            className="p-2 text-slate-400 hover:text-rose-400 hover:bg-slate-800/80 rounded-lg transition-all duration-200"
            title="Delete Project"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        </div>

        <Link
          to={`/projects/${project.id}`}
          className="inline-flex items-center gap-2 px-4 py-2 bg-slate-800/50 hover:bg-emerald-600/20 text-emerald-400 border border-slate-700 hover:border-emerald-500/30 text-sm font-medium rounded-lg transition-all duration-200 group/btn"
        >
          Workspace
          <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover/btn:translate-x-1" />
        </Link>
      </div>
    </div>
  );
};
