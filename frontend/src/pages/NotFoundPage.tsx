import React from 'react';
import { Link } from 'react-router-dom';
import { FileQuestion, ArrowLeft } from 'lucide-react';

export const NotFoundPage: React.FC = () => {
  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] text-center p-6 space-y-6 animate-fade-in-up">
      <div className="p-5 glass-card rounded-full animate-float">
        <FileQuestion className="h-14 w-14 text-indigo-400" />
      </div>
      <div className="space-y-2">
        <h1 className="text-5xl font-extrabold tracking-tight font-heading gradient-text">404</h1>
        <p className="text-lg font-semibold text-white font-heading">Page Not Found</p>
      </div>
      <p className="text-slate-400 max-w-md text-sm leading-relaxed">
        The requested page does not exist or has been moved.
      </p>
      <Link
        to="/"
        className="inline-flex items-center gap-2 px-5 py-2.5 gradient-btn text-white text-sm font-medium rounded-lg"
      >
        <ArrowLeft className="h-4 w-4" />
        Return to Dashboard
      </Link>
    </div>
  );
};
