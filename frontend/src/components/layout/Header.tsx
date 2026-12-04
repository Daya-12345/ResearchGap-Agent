import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { BookOpen, XCircle, Moon, Sun } from 'lucide-react';
import { healthApi } from '../../api/healthApi';
import { useTheme } from '../../contexts/ThemeContext';

export const Header: React.FC = () => {
  const [isBackendHealthy, setIsBackendHealthy] = useState<boolean | null>(null);
  const { theme, toggleTheme } = useTheme();

  useEffect(() => {
    let isMounted = true;
    healthApi
      .check()
      .then(() => {
        if (isMounted) setIsBackendHealthy(true);
      })
      .catch(() => {
        if (isMounted) setIsBackendHealthy(false);
      });
    return () => {
      isMounted = false;
    };
  }, []);

  return (
    <header className="sticky top-0 z-30 glass-header">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo Branding */}
          <Link to="/" className="flex items-center gap-3 group">
            <div className="p-2 bg-indigo-600 rounded-lg group-hover:bg-indigo-500 transition-all duration-300 group-hover:shadow-[0_0_20px_rgba(99,102,241,0.4)] group-hover:scale-105">
              <BookOpen className="h-5 w-5 text-white" />
            </div>
            <div>
              <span className="font-heading font-bold text-lg tracking-tight gradient-text-brand">
                ResearchGap Agent
              </span>
              <span className="ml-2 px-2 py-0.5 text-[10px] font-semibold tracking-wide uppercase rounded bg-indigo-500/15 text-indigo-300 border border-indigo-500/25">
                Backend API Connected
              </span>
            </div>
          </Link>

          {/* Right side controls */}
          <div className="flex items-center gap-3">
            <button
              onClick={toggleTheme}
              className="p-2 rounded-full hover:bg-slate-800/50 text-slate-400 hover:text-slate-200 transition-colors"
              title="Toggle Theme"
            >
              {theme === 'dark' ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
            </button>
            <div className="flex items-center gap-2 text-xs text-slate-400 glass-panel px-3 py-1.5 rounded-full">
              <span className="font-medium">Backend API:</span>
              {isBackendHealthy === null ? (
                <span className="text-slate-400 flex items-center gap-1.5">
                  <span className="inline-block h-2 w-2 rounded-full bg-slate-500 animate-pulse" />
                  Checking...
                </span>
              ) : isBackendHealthy ? (
                <span className="flex items-center gap-1.5 text-emerald-400 font-medium">
                  <span className="relative flex h-2 w-2">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
                    <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-400" />
                  </span>
                  Online
                </span>
              ) : (
                <span className="flex items-center gap-1 text-rose-400 font-medium">
                  <XCircle className="h-3.5 w-3.5" /> Offline
                </span>
              )}
            </div>
          </div>
        </div>
      </div>
    </header>
  );
};
