import React, { useState } from 'react';
import { NavLink, useParams } from 'react-router-dom';
import { LayoutDashboard, FolderKanban, FileText, Sparkles, Search, Compass } from 'lucide-react';
import { ChangePasswordModal } from '../auth/ChangePasswordModal';

export const Sidebar: React.FC = () => {
  const { projectId } = useParams<{ projectId?: string }>();
  const [showChangePassword, setShowChangePassword] = useState(false);

  const navLinkClasses = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200 group/nav relative ${
      isActive
        ? 'bg-emerald-600/15 text-white border border-emerald-500/25 shadow-[0_0_12px_rgba(16,185,129,0.1)]'
        : 'text-slate-400 hover:text-white hover:bg-slate-800/60 hover:translate-x-1'
    }`;

  const activeIndicator = (isActive: boolean) =>
    isActive ? (
      <span className="absolute left-0 top-2 bottom-2 w-[3px] rounded-r-full bg-gradient-to-b from-emerald-400 to-emerald-600" />
    ) : null;

  return (
    <aside className="w-64 glass-sidebar flex flex-col flex-shrink-0 min-h-[calc(100vh-4rem)] custom-scrollbar overflow-y-auto">
      <div className="p-4 space-y-6">
        {/* Navigation Section */}
        <div>
          <div className="px-3 mb-3 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
            Main Menu
          </div>
          <nav className="space-y-1">
            <NavLink to="/" end className={navLinkClasses}>
              {({ isActive }) => (
                <>
                  {activeIndicator(isActive)}
                  <LayoutDashboard className={`h-4 w-4 transition-colors ${isActive ? 'text-emerald-400' : 'text-slate-500 group-hover/nav:text-emerald-400'}`} />
                  Projects Dashboard
                </>
              )}
            </NavLink>
          </nav>
        </div>

        {/* Active Workspace Navigation */}
        {projectId && (
          <div>
            {/* Gradient divider */}
            <div className="h-px bg-gradient-to-r from-transparent via-slate-700/50 to-transparent mb-4" />
            <div className="px-3 mb-3 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
              Active Workspace
            </div>
            <nav className="space-y-1">
              <NavLink to={`/projects/${projectId}`} end className={navLinkClasses}>
                {({ isActive }) => (
                  <>
                    {activeIndicator(isActive)}
                    <FolderKanban className={`h-4 w-4 transition-colors ${isActive ? 'text-emerald-400' : 'text-slate-500 group-hover/nav:text-emerald-400'}`} />
                    Project Summary
                  </>
                )}
              </NavLink>

              <NavLink to={`/projects/${projectId}/papers`} className={navLinkClasses}>
                {({ isActive }) => (
                  <>
                    {activeIndicator(isActive)}
                    <FileText className={`h-4 w-4 transition-colors ${isActive ? 'text-emerald-400' : 'text-slate-500 group-hover/nav:text-emerald-400'}`} />
                    Papers Management
                  </>
                )}
              </NavLink>

              <NavLink to={`/projects/${projectId}/analysis`} className={navLinkClasses}>
                {({ isActive }) => (
                  <>
                    {activeIndicator(isActive)}
                    <Sparkles className={`h-4 w-4 transition-colors ${isActive ? 'text-emerald-400' : 'text-slate-500 group-hover/nav:text-emerald-400'}`} />
                    Paper Analysis
                  </>
                )}
              </NavLink>

              <NavLink to={`/projects/${projectId}/gaps`} className={navLinkClasses}>
                {({ isActive }) => (
                  <>
                    {activeIndicator(isActive)}
                    <Compass className={`h-4 w-4 transition-colors ${isActive ? 'text-amber-400' : 'text-slate-500 group-hover/nav:text-amber-400'}`} />
                    Research Gaps
                  </>
                )}
              </NavLink>

              <NavLink to={`/projects/${projectId}/search`} className={navLinkClasses}>
                {({ isActive }) => (
                  <>
                    {activeIndicator(isActive)}
                    <Search className={`h-4 w-4 transition-colors ${isActive ? 'text-emerald-400' : 'text-slate-500 group-hover/nav:text-emerald-400'}`} />
                    Semantic Search
                  </>
                )}
              </NavLink>
            </nav>
          </div>
        )}
      </div>
      <div className="mt-auto p-4 space-y-2">
        <button
          onClick={() => setShowChangePassword(true)}
          className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200 text-slate-400 hover:text-white hover:bg-slate-800/60 w-full text-left"
        >
          <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
          </svg>
          Change Password
        </button>
        <button
          onClick={() => {
            localStorage.removeItem('access_token');
            window.location.href = '/login';
          }}
          className="flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200 text-slate-400 hover:text-white hover:bg-slate-800/60 w-full text-left"
        >
          <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
          </svg>
          Logout
        </button>
      </div>

      {showChangePassword && (
        <ChangePasswordModal onClose={() => setShowChangePassword(false)} />
      )}
    </aside>
  );
};
