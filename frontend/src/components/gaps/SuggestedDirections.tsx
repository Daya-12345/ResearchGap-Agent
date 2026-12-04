import React from 'react';
import { Compass } from 'lucide-react';

interface SuggestedDirectionsProps {
  directions: string[];
}

export const SuggestedDirections: React.FC<SuggestedDirectionsProps> = ({ directions }) => {
  if (!directions || directions.length === 0) {
    return (
      <div className="text-xs text-slate-500 italic p-3 glass-panel rounded-lg">
        No suggested research directions available.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <h5 className="text-xs font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
        <Compass className="h-3.5 w-3.5 text-indigo-400" />
        Suggested Research Directions ({directions.length})
      </h5>
      <div className="bg-indigo-500/5 border border-indigo-500/15 p-4 rounded-xl hover:bg-indigo-500/8 transition-colors duration-200">
        <ul className="space-y-2 text-xs text-indigo-200/90">
          {directions.map((direction, idx) => (
            <li key={idx} className="flex items-start gap-2">
              <span className="h-1.5 w-1.5 rounded-full bg-indigo-400 mt-1.5 flex-shrink-0" />
              <span className="leading-relaxed">{direction}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
};
